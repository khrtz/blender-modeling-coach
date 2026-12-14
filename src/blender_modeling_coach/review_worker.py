"""Local inference in a separate, isolated Python interpreter. Never imports bpy."""

import base64
import http.client
import json
import sys
from pathlib import Path

MODELS = ("qwen3:8b", "qwen2.5:7b", "qwen3-vl:4b")
VISION = "qwen3-vl:4b"


EDITS = {
    "narrow": ("左右の幅を少し絞る", "Narrow the width", "S X X 0.97"),
    "widen": ("左右の幅を少し広げる", "Widen the form", "S X X 1.03"),
    "deepen": ("奥行きを少し増やす", "Add depth", "S Y Y 1.03"),
    "flatten": ("奥行きを少し抑える", "Reduce depth", "S Y Y 0.97"),
    "raise": ("少し上げる", "Raise slightly", "G Z Z"),
    "lower": ("少し下げる", "Lower slightly", "G Z Z"),
    "left": ("少し左へ寄せる", "Move slightly left", "G X X"),
    "right": ("少し右へ寄せる", "Move slightly right", "G X X"),
    "forward": ("少し手前へ出す", "Bring slightly forward", "G Y Y"),
    "back": ("少し奥へ引く", "Push slightly back", "G Y Y"),
}


def response_schema(ids, edits):
    item = {
        "target": {"type": "string", "enum": list(ids)},
        "edit": {"type": "string", "enum": sorted(edits)},
        **{k: {"type": "string"} for k in ("why", "check")},
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["advice"],
        "properties": {
            "advice": {
                "type": "array",
                "minItems": 1,
                "maxItems": min(len(ids), 2),
                "items": {
                    "type": "object",
                    "properties": item,
                    "required": list(item),
                    "additionalProperties": False,
                },
            }
        },
    }


def validate(answer, ids):
    rows = answer.get("advice") if isinstance(answer, dict) else None
    if not isinstance(rows, list) or not 1 <= len(rows) <= 3:
        raise ValueError("Expected one to three suggestions")
    result = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"target", "why", "edit", "check"}:
            raise ValueError("Missing advice fields")
        if not all(
            isinstance(x, str) and x.strip() and len(x) <= 220 and "\x00" not in x for x in row.values()
        ):
            raise ValueError("Invalid advice text")
        if row["target"] not in ids or row["edit"] not in ("inspect", *EDITS):
            raise ValueError("Unknown target")
        if not any(prev["target"] == row["target"] for prev in result):
            result.append({k: " ".join(v.split()) for k, v in row.items()})
    return result


def checked(answer, targets):
    lookup = {t["id"]: t for t in targets}
    rows = validate(answer, lookup)
    for row in rows:
        allowed = lookup[row["target"]]["allowed_edits"]
        if allowed == ["inspect"]:
            row["edit"] = "inspect"
    filtered = [row for row in rows if row["edit"] in lookup[row["target"]]["allowed_edits"]]
    if not filtered:
        raise ValueError("No supported edit")
    return filtered


def request_body(packet):
    model = packet["model"]
    if model not in MODELS:
        raise ValueError("Unsupported model")
    evidence = packet["review"]
    ids = [item["id"] for item in evidence["targets"]]
    vision = model == VISION
    language = "日本語。短く自然な日本語だけで答える。" if packet["language"] == "ja" else "English only."
    context = (
        """You are a precise Blender modeling teacher helping a beginner. Write in """
        + language
        + """
Give ONE useful correction. A second is optional only for unrelated defects.
The goal is context only. Use the actual base mesh.
Keep why and check under 60 characters each. Explain the measurement in relation to the goal.
Each check describes what to look for after the change, e.g. silhouette or edge spacing.
Do not include any shortcuts, commands or step instructions in why or check.
For a T target use edit=inspect. The software will supply a verified procedure.
For S or R choose one listed allowed_edit to explore the design. Explain it as a hypothesis.
S is a user selection, prioritize it if provided. R1..R9 are neutral front-view regions, left to right,
top row R1 R2 R3, middle R4 R5 R6, bottom R7 R8 R9. Each spans all depths. For S or R give a design
experiment, not an unverified defect. Do not assign invented anatomy, materials or deformation.
X right, Z up, Y depth. Band 0 = bottom. Width and depth are fractions of total local width and depth.
R_TOP, R_MID, R_LOW are full-width groups at the top, middle, bottom. Prefer them for symmetric edits.
For tapering or slimming choose narrow, for width choose widen, for thickness choose deepen or flatten.
Use raise/lower only for height. Never shift one corner to taper a symmetric shape.
Open borders can be intentional. Respect purpose, e.g. thin tips on hair. Focus on one issue per target.
"""
    )
    message = {
        "role": "user",
        "content": json.dumps({"goal": packet["goal"], **evidence}, ensure_ascii=False),
    }
    if vision:
        context += "Image panels left to right: front with thirds, right side, oblique. Clay base mesh only."
        if packet["projection"].get("highlight"):
            context += " Orange marks fully selected faces, if present."
        message["images"] = [base64.b64encode(project(**packet["projection"])).decode("ascii")]
    else:
        context += "You only have measurements. Never claim to see rendering, silhouette details or colors."
    return {
        "model": model,
        "messages": [{"role": "system", "content": context}, message],
        "format": response_schema(ids, {edit for t in evidence["targets"] for edit in t["allowed_edits"]}),
        "stream": False,
        **({"think": False} if model == "qwen3:8b" else {}),
        "keep_alive": "45s",
        "options": {
            "temperature": 0.1,
            "num_predict": 350,
            "num_ctx": 8192 if vision else 4096,
            **({"num_gpu": 0} if packet.get("cpu", False) else {}),
        },
    }


def infer(packet):
    body = request_body(packet)
    # Direct loopback, fixed allowlist, no proxies, browser credentials, cloud tags or redirects.
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=150)
    try:
        conn.request("POST", "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("model" if response.status == 404 else "server")
        payload = json.loads(response.read(1000000))
    finally:
        conn.close()
    raw = json.loads(payload["message"]["content"])
    return checked(raw, packet["review"]["targets"])


def project(points, triangles, size=384, highlight=()):
    """Three orthographic depth-buffered clay views of only the supplied mesh, encoded as PNG."""
    import struct
    import zlib

    import numpy as np

    vertices = np.asarray(points, dtype=float)
    faces = np.asarray(triangles, dtype=int)
    tiles = []
    for front, up in [((0, -1, 0), (0, 0, 1)), ((1, 0, 0), (0, 0, 1)), ((0.7, -1, 0.56), (0, 0, 1))]:
        forward = np.asarray(front) / np.linalg.norm(front)
        right = np.cross(up, forward)
        right /= np.linalg.norm(right)
        xyz = vertices @ np.stack((right, np.cross(right, forward), forward)).T
        # Screen Y increases downwards.
        scale = (size * 0.86) / max(1e-12, np.ptp(xyz[:, :2], axis=0).max())
        xyz = (xyz - (xyz.max(0) + xyz.min(0)) / 2) * scale
        xyz[:, :2] += size / 2
        pixels = np.full((size, size, 3), [239, 242, 247], dtype=np.uint8)
        depth = np.full((size, size), -np.inf)
        tris = xyz[faces]
        a, b, c = tris.transpose(1, 0, 2)
        normals = np.cross(b - a, c - a)
        normals /= np.maximum(1e-12, np.linalg.norm(normals, axis=1)[:, None])
        normals[normals[:, 2] < 0] *= -1
        shade = np.clip(0.53 + normals @ [-0.23, -0.32, 0.20], 0.14, 1)
        colors = (shade[:, None] * [175, 201, 226]).astype(np.uint8)
        if highlight:
            selected = np.isin(faces, highlight).all(axis=1)
            colors[selected] = (240, 92, 53)
        low = np.ceil(tris.min(axis=1)[:, :2]).astype(int)
        high = np.floor(tris.max(axis=1)[:, :2]).astype(int)
        for i in np.flatnonzero((low <= high).all(axis=1)):
            x0, y0 = low[i]
            x1, y1 = high[i] + 1
            p, q, r = tris[i]
            u, v = q - p, r - p
            det = u[0] * v[1] - u[1] * v[0]
            if abs(det) < 1e-9:
                continue
            dx = np.arange(x0, x1) - p[0]
            dy = np.arange(y0, y1)[:, None] - p[1]
            s = (dx * v[1] - dy * v[0]) / det
            t = (dy * u[0] - dx * u[1]) / det
            z = p[2] + s * u[2] + t * v[2]
            old = depth[y0:y1, x0:x1]
            mask = (s >= -1e-7) & (t >= -1e-7) & (s + t <= 1.0000001) & (z > old)
            old[mask] = z[mask]
            pixels[y0:y1, x0:x1][mask] = colors[i]
        if not tiles:
            for axis in (0, 1):
                for k in (1, 2):
                    pos = round(xyz[:, axis].min() + k * np.ptp(xyz[:, axis]) / 3)
                    if np.ptp(xyz[:, axis]) > 1:
                        if axis == 0:
                            pixels[::2, pos] = (221, 118, 73)
                        else:
                            pixels[pos, ::2] = (221, 118, 73)
        pixels[:, 0] = (200, 205, 212)
        tiles.append(pixels)
    image = np.concatenate(tiles, axis=1)

    def chunk(name, body):
        return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))

    header = struct.pack(">2I5B", size * 3, size, 8, 2, 0, 0, 0)
    rows = b"".join(b"\0" + row.tobytes() for row in image)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )


def main():
    try:
        packet = json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
        data = {"advice": infer(packet)}
    except (TimeoutError, ConnectionError, OSError):
        data = {"error": "offline"}
    except ValueError as exc:
        data = {"error": str(exc) if str(exc) in {"model", "server"} else "format"}
    except Exception:
        data = {"error": "format"}
    Path(sys.argv[2]).write_text(json.dumps(data), encoding="utf8")


if __name__ == "__main__":
    main()
