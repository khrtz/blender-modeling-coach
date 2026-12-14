"""Local inference in a separate, isolated Python interpreter. Never imports bpy."""

import base64
import http.client
import json
import sys
from pathlib import Path

if __name__ == "__main__" and not __package__:
    # Blender runs this file via python -I. Resolve only the installed package's siblings.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = Path(__file__).resolve().parent.name

from .plans import EDITS  # noqa: E402
from .projection import project as project  # noqa: E402

MODELS = ("qwen3-vl:4b-instruct", "qwen3:8b", "qwen2.5:7b")
VISION = "qwen3-vl:4b-instruct"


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
    if not ids:
        raise ValueError("No targets")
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
        context += " Image panels left to right: front with thirds, right side, oblique. Clay base mesh only."
        if packet["projection"].get("highlight"):
            context += " Orange marks selected vertices and faces."
        message["images"] = [base64.b64encode(project(**packet["projection"])).decode("ascii")]
        if packet.get("reference"):
            message["images"].append(packet["reference"])
            context += " The second image is a style reference. Compare proportions, not surface color."
        context += " For shape advice, cite a named view. Never infer normals from clay colors."
    else:
        context += "You only have measurements. Never claim to see rendering, silhouette details or colors."
    return {
        "model": model,
        "messages": [{"role": "system", "content": context}, message],
        "format": response_schema(ids, {edit for t in evidence["targets"] for edit in t["allowed_edits"]}),
        "stream": False,
        **({"think": False} if model == "qwen3:8b" else {}),
        "keep_alive": "2m",
        "options": {
            "seed": 27,
            "temperature": 0.1,
            "num_predict": 480,
            "num_ctx": 8192 if vision else 4096,
            **({"num_gpu": 0} if packet.get("cpu", False) else {}),
        },
    }


def infer(packet):
    body = request_body(packet)
    # Direct loopback, fixed allowlist, no proxies, browser credentials, cloud tags or redirects.
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=330)
    try:
        conn.request("POST", "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("model" if response.status == 404 else "server")
        payload = json.loads(response.read(1000000))
        if payload.get("done_reason") == "length":
            raise ValueError("length")
    finally:
        conn.close()
    raw = json.loads(payload["message"]["content"])
    return checked(raw, packet["review"]["targets"])


def main():
    try:
        packet = json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
        data = {"advice": infer(packet)}
    except TimeoutError:
        data = {"error": "timeout"}
    except (ConnectionError, OSError):
        data = {"error": "offline"}
    except ValueError as exc:
        data = {"error": str(exc) if str(exc) in {"model", "server", "length"} else "format"}
    except Exception:
        data = {"error": "format"}
    Path(sys.argv[2]).write_text(json.dumps(data), encoding="utf8")


if __name__ == "__main__":
    main()
