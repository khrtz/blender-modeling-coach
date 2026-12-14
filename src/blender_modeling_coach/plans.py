"""Single source of truth for model choices, Blender keystrokes and trial geometry."""

from __future__ import annotations

from dataclasses import dataclass
from math import fsum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .review import Mesh, Review


@dataclass(frozen=True)
class Edit:
    ja: str
    en: str
    axis: int
    scale: bool
    factor: float

    def amount(self, extent):
        # Match the rounded scalar typed into Blender with the trial calculation.
        return self.factor if self.scale else round(self.factor * max(extent), 10)

    def keys(self, extent):
        axis = "XYZ"[self.axis]
        value = f"{self.amount(extent):.10f}".rstrip("0").rstrip(".")
        return f"{'S' if self.scale else 'G'} {axis} {axis} {value}"


EDITS = {
    "narrow": Edit("左右の幅を絞る", "Narrow the width", 0, True, 0.97),
    "widen": Edit("左右の幅を広げる", "Widen the form", 0, True, 1.03),
    "deepen": Edit("奥行きを増やす", "Add depth", 1, True, 1.03),
    "flatten": Edit("奥行きを抑える", "Reduce depth", 1, True, 0.97),
    "raise": Edit("少し上げる", "Raise slightly", 2, False, 0.015),
    "lower": Edit("少し下げる", "Lower slightly", 2, False, -0.015),
    "left": Edit("少し左へ寄せる", "Move slightly left", 0, False, -0.015),
    "right": Edit("少し右へ寄せる", "Move slightly right", 0, False, 0.015),
    "forward": Edit("少し手前へ出す", "Bring slightly forward", 1, False, -0.015),
    "back": Edit("少し奥へ引く", "Push slightly back", 1, False, 0.015),
}


def instruction(review: Review, row, language):
    target = review.targets[row["target"]]
    if row["edit"] not in target.allowed_edits:
        raise ValueError("Invalid edit for this region")
    if target.action:
        return target.action
    edit = EDITS[row["edit"]]
    keys = edit.keys(review.summary["local_extent_xyz"])
    if language == "ja":
        return (
            f"{edit.ja}案。座標系はグローバル、基点は中点。プロポーショナル編集をオフにして {keys} → Enter。"
        )
    return f"{edit.en}. Use Global orientation, Median Point and proportional editing off. {keys} → Enter."


@dataclass(frozen=True)
class Trial:
    points: tuple[tuple[float, float, float], ...]
    axis: int
    before: float
    after: float
    scale: bool

    def metric(self, language):
        label = (
            ("幅", "奥行き", "高さ")[self.axis]
            if language == "ja"
            else ("Width", "Depth", "Height")[self.axis]
        )
        if not self.scale:
            label = "XYZ"[self.axis] + (" 中心" if language == "ja" else " center")
        return f"{label}  {self.before:.5g} → {self.after:.5g}"


def trial(mesh: Mesh, review: Review, row) -> Trial:
    """Apply one validated delta to a detached value object, never to a Blender datablock."""
    if mesh.fingerprint() != review.fingerprint:
        raise ValueError("Mesh changed")
    target = review.targets[row["target"]]
    name = row["edit"]
    if name not in target.allowed_edits or name not in EDITS:
        raise ValueError("Not a shape proposal")
    edit = EDITS[name]
    axis = edit.axis
    amount = edit.amount(review.summary["local_extent_xyz"])
    selected = target.vertices
    values = [mesh.points[i][axis] for i in selected]
    center = fsum(values) / len(values)
    points = list(mesh.points)
    for i, x in zip(selected, values):
        p = list(points[i])
        p[axis] = center + (x - center) * amount if edit.scale else x + amount
        points[i] = tuple(p)
    if edit.scale:
        before = max(values) - min(values)
        after = before * amount
    else:
        before, after = center, center + amount
    if before == after:
        raise ValueError("Trial would have no effect")
    return Trial(tuple(points), axis, before, after, edit.scale)
