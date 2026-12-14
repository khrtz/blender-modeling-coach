"""Grounded review targets. The inference process never supplies vertex indices."""

from __future__ import annotations

import hashlib
import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from struct import pack

from .plans import instruction as instruction


@dataclass(frozen=True)
class Mesh:
    points: tuple[tuple[float, float, float], ...]
    edges: tuple[tuple[int, int], ...]
    faces: tuple[tuple[int, ...], ...]

    def fingerprint(self):
        h = hashlib.blake2b(digest_size=20)
        h.update(pack("<III", len(self.points), len(self.edges), len(self.faces)))
        for p in self.points:
            h.update(pack("<3d", *p))
        for group in (self.edges, self.faces):
            for indices in group:
                h.update(pack(f"<{len(indices) + 1}I", len(indices), *indices))
        return h.hexdigest()


@dataclass(frozen=True)
class Target:
    code: str
    kind: str
    vertices: tuple[int, ...]
    count: int
    evidence: str
    action: str
    check: str
    allowed_edits: tuple[str, ...]

    def describe(self):
        return {
            "id": self.code,
            "kind": self.kind,
            "allowed_edits": list(self.allowed_edits),
            "n": self.count,
            "vertices": len(self.vertices),
            "fact": self.evidence,
            "possible_tool": self.action,
            "verify": self.check,
        }


@dataclass
class Review:
    fingerprint: str
    summary: dict
    targets: dict[str, Target]

    def payload(self):
        return {"geometry": self.summary, "targets": [t.describe() for t in self.targets.values()]}


# An observation, a reversible first step, and an acceptance test. No automatic repair.
GUIDES = {
    "overlap": (
        ("3面以上で共有する辺", "Edges with three or more incident faces"),
        (
            "Alt+Z で透過し、3 で面選択。重複した内側の面だけを確認して X → 面。",
            "Use Alt+Z and face mode (3). Inspect internal duplicates before X → Faces.",
        ),
        (
            "必要な表面を残し、同じ辺を共有する面が2枚以内か再検査。",
            "Recheck edge use and preserve the intended shell.",
        ),
    ),
    "collapsed": (
        ("面積がほぼゼロの面", "Near-zero area faces"),
        (
            "テンキー . で寄る。重なりが意図しない頂点だけを2点選び M → 中心。",
            "Frame with Numpad . and select only an unintended coincident pair before M → At Center.",
        ),
        ("毛先や縫い目を残したまま、つぶれた面が減ったか確認。", "Check that seams and tips survive."),
    ),
    "winding": (
        (
            "隣の面と辺の向きが揃い、表裏が不連続",
            "Adjacent faces traverse a shared edge in the same direction",
        ),
        (
            "面の向きを表示。閉じた一続きの殻なら、上にカーソルを置いて L → Shift+N。",
            "Show Face Orientation. For a closed shell, hover it, press L then Shift+N.",
        ),
        (
            "外から見た色がそろうか確認。開いた面は意図した側から見る。",
            "Check from the intended outside of the shell.",
        ),
    ),
    "loose": (
        ("面につながらない頂点", "Vertices unused by faces"),
        (
            "線のガイドや保留中の頂点か確認。不要な分だけ選び直して X → 頂点。",
            "Check for intentional guides. Reselect only unwanted points before X → Vertices.",
        ),
        ("必要なガイドや輪郭が消えていないか確認。", "Preserve intentional wire guides and contours."),
    ),
    "boundary": (
        ("閉じたい形に残る境界辺", "Open edges on a requested closed surface"),
        (
            "2 で辺選択。穴の縁を Alt+左クリック。単純な四辺の穴なら F で面を張る。",
            "Use edge mode (2), Alt-click the rim. Use F only for a simple four-sided gap.",
        ),
        (
            "意図した開口部をふさがず、裏から光が抜けないか確認。",
            "Keep intended openings. Check for light leaks.",
        ),
    ),
    "sliver": (
        ("最長辺が最短辺の15倍を超える面", "Faces with edge ratio above 15"),
        (
            "細い側の辺を 2 で選び直し、G を2回。隣の面の幅を見ながら少しずつ滑らせる。",
            "Reselect a short-side edge in edge mode. Press G twice and slide gradually.",
        ),
        (
            "輪郭を保ち、曲げた時の折れや影の飛びが減るか確認。",
            "Check bends and shading without losing the silhouette.",
        ),
    ),
    "ngon": (
        ("曲げる予定の形にある5角以上の面", "Faces with five or more corners on a deforming mesh"),
        (
            "1 で頂点選択。面を横切る2点だけを選び J で分割。曲がる方向に輪をつなぐ。",
            "Use vertex mode (1). Select a pair across a face and J to split along a bend.",
        ),
        (
            "実際に曲げ、面の折れを確認。動かないふたなら変更は不要。",
            "Test the bend. Rigid caps may be fine.",
        ),
    ),
    "pole": (
        ("辺が6本以上集まる頂点", "Vertices incident to six or more edges"),
        (
            "頂点を一つだけ選び G を2回。曲がりの弱い所へ滑らせる候補を探す。",
            "Select one vertex. Try G twice to slide it toward a flatter area.",
        ),
        ("曲げた時の放射状のしわが減るか、変更前と比較。", "Compare pinching under deformation."),
    ),
}


def bounds(points):
    return [(min(axis), max(axis)) for axis in zip(*points)]


def normalized(points):
    bb = bounds(points)
    span = [b - a for a, b in bb]
    if not max(span):
        raise ValueError("Mesh has no extent / すべての点が同じ位置です")
    coords = [tuple((p[i] - a) / (b - a) if b > a else 0.5 for i, (a, b) in enumerate(bb)) for p in points]
    return coords, span


def _area_vector(points, face):
    # Newell's formula works on planar n-gons and avoids an arbitrary fan diagonal.
    return [
        sum(
            (points[a][j] - points[b][j]) * (points[a][k] + points[b][k])
            for a, b in zip(face, face[1:] + face[:1])
        )
        for j, k in ((1, 2), (2, 0), (0, 1))
    ]


def _components(elements):
    """Join adjacent observations so a button selects one local problem at a time."""
    parent = {}

    def root(i):
        parent.setdefault(i, i)
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for item in elements:
        for i in item:
            parent[root(i)] = root(item[0])
    groups = defaultdict(set)
    counts = Counter()
    for item in elements:
        group = root(item[0])
        groups[group].update(item)
        counts[group] += 1
    return sorted(
        ((counts[k], tuple(sorted(v))) for k, v in groups.items()), key=lambda item: (-item[0], item[1][0])
    )


def inspect_mesh(mesh: Mesh, mode="general", language="ja", focus=()):
    """Analyze local-space base topology. The front grid uses X right, Z up."""
    if mode not in ("general", "closed", "deform", "hair") or language not in ("ja", "en"):
        raise ValueError("unknown review mode or language")
    pts = mesh.points
    if not pts or not mesh.faces or not all(math.isfinite(v) for p in pts for v in p):
        raise ValueError("Select a mesh with faces / 面のあるメッシュを選択してください")
    coords, span = normalized(pts)
    ja = language == "ja"
    issues = defaultdict(list)
    usage, balance, valence = Counter(), Counter(), Counter()
    used = set()
    for face in mesh.faces:
        if len(face) < 3 or min(face) < 0 or max(face) >= len(pts):
            raise ValueError("Invalid face indices")
        used.update(face)
        sides = list(zip(face, face[1:] + face[:1]))
        lengths = []
        for a, b in sides:
            edge = (min(a, b), max(a, b))
            usage[edge] += 1
            balance[edge] += 1 if a < b else -1
            lengths.append(math.dist(pts[a], pts[b]))
        longest = max(lengths)
        if min(lengths) == 0 or math.hypot(*_area_vector(pts, face)) <= longest**2 * 1e-8:
            issues["collapsed"].append(face)
        elif longest > 15 * min(lengths):
            issues["sliver"].append(face)
        if mode == "deform" and len(face) > 4:
            issues["ngon"].append(face)
    for edge, n in usage.items():
        valence.update(edge)
        if n > 2:
            issues["overlap"].append(edge)
        elif n == 2 and balance[edge]:
            issues["winding"].append(edge)
        elif n == 1 and mode == "closed":
            issues["boundary"].append(edge)
    if mode == "deform":
        issues["pole"] = [(i,) for i, n in valence.items() if n >= 6]
    loose = set(range(len(pts))) - used
    if loose:
        issues["loose"] = [tuple(sorted(loose))]
    summary = {
        "mode": mode,
        "vertices": len(pts),
        "faces": len(mesh.faces),
        "quads": sum(len(f) == 4 for f in mesh.faces),
        "open_edges": sum(n == 1 for n in usage.values()),
        "local_extent_xyz": [float(f"{v:.7g}") for v in span],
        "observations": {k: len(v) for k, v in issues.items() if v},
    }
    if loose:
        summary["observations"]["loose"] = len(loose)
    targets = {}

    def add(code, kind, indices, n, fact, action="", check=""):
        edits = ["inspect"]
        if kind in ("region", "selection"):
            edits = ["raise", "lower", "left", "right", "forward", "back"]
            bb = bounds([pts[i] for i in indices])
            if bb[0][0] < bb[0][1]:
                edits.extend(("narrow", "widen"))
            if bb[1][0] < bb[1][1]:
                edits.extend(("flatten", "deepen"))
        targets[code] = Target(code, kind, tuple(indices), n, fact, action, check, tuple(edits))

    def location(indices):
        box = bounds([coords[i] for i in indices])
        return " ".join(f"{axis} {a:.0%}–{b:.0%}" for axis, (a, b) in zip("XYZ", box))

    selected = tuple(sorted(set(focus)))
    if any(i < 0 or i >= len(pts) for i in selected):
        raise ValueError("Invalid vertex selection")
    if selected:
        add(
            "S",
            "selection",
            selected,
            len(selected),
            ("選択範囲 " if ja else "Selection ") + location(selected),
        )
    for kind, guide in GUIDES.items():
        if not issues[kind]:
            continue
        groups = _components(issues[kind])
        if selected:
            mask = set(selected)
            groups.sort(key=lambda g: not any(i in mask for i in g[1]))
        for n, indices in groups[:2]:
            if kind == "loose":
                n = len(indices)
            title, action, check = (pair[0 if ja else 1] for pair in guide)
            add(
                f"T{len(targets) + 1}",
                kind,
                indices,
                n,
                f"{title} × {n}   {location(indices)}",
                action,
                check,
            )
    # Regions are neutral handles for aesthetic advice, even on clean meshes.
    cells = defaultdict(list)
    for i, (x, _, z) in enumerate(coords):
        row = 2 - min(2, int(z * 3))
        col = min(2, int(x * 3))
        cells[row * 3 + col + 1].append(i)
    for row, label in enumerate(("TOP", "MID", "LOW")):
        keys = [k for k in cells if (k - 1) // 3 == row]
        if len(keys) > 1:
            indices = sorted(i for k in keys for i in cells[k])
            title = ("上部", "中央", "下部")[row] if ja else label
            add(f"R_{label}", "region", indices, len(indices), title + "  " + location(indices))
    for cell, indices in sorted(cells.items()):
        zone = ("左上", "上中央", "右上", "左中央", "中央", "右中央", "左下", "下中央", "右下")[cell - 1]
        add(f"R{cell}", "region", indices, len(indices), (zone + "  " if ja else "") + location(indices))
    profile = []
    for band in range(6):
        section = [p for p in coords if min(5, int(p[2] * 6)) == band]
        if section:
            profile.append([band, len(section), *[round(b - a, 3) for a, b in bounds(section)[:2]]])
    summary["bottom_to_top_band_n_width_depth"] = profile
    return Review(mesh.fingerprint(), summary, targets)


def ai_evidence(review, scope="auto", axis="any", matches=None):
    """Choose targets before prompting. Never let an unrelated defect hide a silhouette request."""
    if scope not in {"auto", "form", "repair"}:
        raise ValueError("Unknown review scope")
    data = review.payload()
    targets = data["targets"]
    issues = [t for t in targets if t["kind"] in GUIDES]
    selection = [t for t in targets if t["kind"] == "selection"]
    regions = [t for t in targets if t["kind"] == "region"]
    if scope == "repair":
        selected = issues
    elif scope == "form":
        selected = selection or regions
    else:
        selected = selection + issues or regions
    constraints = {
        "any": None,
        "width": {"narrow", "widen"},
        "depth": {"deepen", "flatten"},
        "height": {"raise", "lower"},
        "shift": {"left", "right", "forward", "back"},
    }
    allowed = constraints[axis]
    if matches is not None:
        by_id = {t["id"]: t for t in regions}
        selected = []
        for m in matches:
            t = by_id[m.region]
            t["allowed_edits"] = [m.edit]
            t["width_over_height"] = {
                "current": round(m.current, 4),
                "reference": round(m.goal, 4),
                "after": round(m.proposed, 4),
            }
            selected.append(t)
    elif allowed and scope == "form":
        for item in selected:
            item["allowed_edits"] = [key for key in item["allowed_edits"] if key in allowed]
        selected = [t for t in selected if t["allowed_edits"]]
    data["scope"] = scope
    data["targets"] = selected[:12]
    for item in data["targets"]:
        del item["possible_tool"], item["verify"]
    return data
