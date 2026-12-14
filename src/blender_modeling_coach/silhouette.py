"""Compare front silhouettes at matching heights. Values are fractions of total height."""

from __future__ import annotations

from dataclasses import dataclass
from statistics import median

from .plans import trial

ROWS = ("R_TOP", "R_MID", "R_LOW")


@dataclass(frozen=True)
class Match:
    region: str
    current: float
    goal: float
    proposed: float
    edit: str

    @property
    def improvement(self):
        return abs(self.current - self.goal) - abs(self.proposed - self.goal)


def alpha_profile(pixels, width, height):
    """Input is Blender bottom-up RGBA. Require a separate transparent background."""
    import numpy as np

    alpha = np.asarray(pixels).reshape(height, width, 4)[::-1, :, 3]
    mask = alpha >= 0.5
    rows = np.flatnonzero(mask.any(axis=1))
    if (
        not len(rows)
        or rows[-1] - rows[0] < 29
        or rows[0] == 0
        or rows[-1] == height - 1
        or mask[:, 0].any()
        or mask[:, -1].any()
    ):
        raise ValueError("透明な余白のある正面図が必要です / Use a front view with clear alpha margins")
    crop = mask[rows[0] : rows[-1] + 1]
    spans = []
    for i in range(9):
        row = crop[int((i + 0.5) * len(crop) / 9)]
        filled = np.flatnonzero(row)
        if len(filled) < 2:
            raise ValueError("途切れのない外形が必要です / Use a continuous silhouette")
        spans.append((filled[-1] - filled[0] + 1) / len(crop))
    return tuple(float(median(spans[k : k + 3])) for k in range(0, 9, 3))


def front_profile(points, edges):
    """Intersect the actual mesh edges with nine horizontal planes, excluding loose guides."""
    import numpy as np

    xyz = np.asarray(points, dtype=float)
    a, b = xyz[np.asarray(edges, dtype=int)].transpose(1, 0, 2)
    top = max(a[:, 2].max(), b[:, 2].max())
    h = top - min(a[:, 2].min(), b[:, 2].min())
    if h <= 0:
        raise ValueError("ローカルZ方向に高さがありません / No local Z extent")
    spans = []
    for i in range(9):
        z = top - h * (i + 0.5) / 9
        hits = ((a[:, 2] <= z) & (b[:, 2] > z)) | ((b[:, 2] <= z) & (a[:, 2] > z))
        x0, z0 = a[hits, 0], a[hits, 2]
        x1, z1 = b[hits, 0], b[hits, 2]
        xs = x0 + (z - z0) * (x1 - x0) / (z1 - z0)
        spans.append(float(np.ptp(xs) / h) if len(xs) > 1 else 0.0)
    return tuple(median(spans[k : k + 3]) for k in range(0, 9, 3))


def match_front(mesh, review, goal):
    """Return only trials which measurably reduce the total and regional width errors."""
    edges = tuple({(min(a, b), max(a, b)) for face in mesh.faces for a, b in zip(face, face[1:] + face[:1])})
    current = front_profile(mesh.points, edges)
    choices = []
    for i, name in enumerate(ROWS):
        target = review.targets.get(name)
        if not target or abs(current[i] - goal[i]) < 0.01:
            continue
        edit = "narrow" if current[i] > goal[i] else "widen"
        if edit not in target.allowed_edits:
            continue
        plan = trial(mesh, review, {"target": name, "edit": edit})
        after = front_profile(plan.points, edges)
        change = Match(name, current[i], goal[i], after[i], edit)
        if change.improvement > 1e-5 and sum(abs(a - b) for a, b in zip(after, goal)) < sum(
            abs(a - b) for a, b in zip(current, goal)
        ):
            choices.append(change)
    return current, sorted(choices, key=lambda c: -c.improvement)
