from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Step:
    title: str
    tool: str
    reason: str
    check: str


@dataclass(frozen=True)
class Lesson:
    title: str
    intent: str
    choices: str
    topology: str
    steps: tuple[Step, ...]


LESSONS = {
    "hair": {
        "ja": Lesson(
            "前髪・横髪",
            "毛先の向きと、房の間の隙間を決める。",
            "太い房は Curve → メッシュ、薄いほつれ毛はカード。まず一本の房で外形を決める。",
            "断面を曲線に沿ってつなぐ。毛先へ断面を絞り、曲がる所にだけ輪を増やす。",
            (
                Step(
                    "大きな流れ",
                    "Bezier Curve / G",
                    "最初に根元・折れる所・毛先を置く。",
                    "正面と横から見て、頭を貫通していないか。",
                ),
                Step(
                    "房の厚み",
                    "Curve Bevel / Alt+S",
                    "断面の太さで房に見える面積を作る。",
                    "横から見た厚みと毛先の細さを比べる。",
                ),
                Step(
                    "面の確認",
                    "Object > Convert > Mesh / Wireframe",
                    "輪の数は曲がり方で決める。",
                    "直線部は少なく、急な曲がりに面があるか。",
                ),
            ),
        ),
        "en": Lesson(
            "Bangs and side locks",
            "Choose the tip direction and negative space between locks.",
            "Sweep a curve for a thick lock; use a card for a thin flyaway. Start with one lock.",
            "Join cross-sections along the path. Taper at the tip and add rings where it bends.",
            (
                Step(
                    "Main flow",
                    "Bezier Curve / G",
                    "Place the root, bend and tip before adding detail.",
                    "Check the front and side for intersection with the head.",
                ),
                Step(
                    "Lock thickness",
                    "Curve Bevel / Alt+S",
                    "Section width controls the visible volume.",
                    "Compare the section thickness and taper from the side.",
                ),
                Step(
                    "Inspect rings",
                    "Object > Convert > Mesh / Wireframe",
                    "Add rings where the form turns.",
                    "Keep straight sections sparse and sharp bends supported.",
                ),
            ),
        ),
    },
    "armor": {
        "ja": Lesson(
            "硬い肩当て",
            "肩を覆う外形と、角の硬さを決める。",
            "薄い殻なら面を押し出して Solidify。箱のような塊なら立方体から削り出す。",
            "低密度の四角面で外形を作る。厚みは Solidify、縁の丸みは Bevel に分ける。",
            (
                Step(
                    "外形の面",
                    "Plane / E / G",
                    "厚みを付ける前に肩を覆う面の輪郭を決める。",
                    "正面・横・斜めで肩との隙間を見る。",
                ),
                Step(
                    "殻の厚み",
                    "Solidify modifier",
                    "表裏を一枚ずつ作らず、厚みだけを調整できる。",
                    "付け根や縁がめり込まないか。",
                ),
                Step(
                    "縁と材質",
                    "Bevel modifier",
                    "少し丸い縁に光が当たると面の変化が読みやすい。",
                    "遠景でも角が読め、寄りでは光が流れるか。",
                ),
            ),
        ),
        "en": Lesson(
            "Rigid shoulder shell",
            "Define the shell silhouette and the hardness of its rim.",
            "Extrude an open surface for a shell; start from a cube for a thicker solid piece.",
            "Keep a sparse quad cage. Use Solidify for thickness and Bevel for edge highlights.",
            (
                Step(
                    "Block the surface",
                    "Plane / E / G",
                    "Place the outline before adding thickness.",
                    "Rotate the view and check clearance around the shoulder.",
                ),
                Step(
                    "Shell thickness",
                    "Solidify modifier",
                    "Keep wall thickness separately adjustable.",
                    "Check the inside rim for intersections.",
                ),
                Step(
                    "Edge highlights",
                    "Bevel modifier",
                    "A small rim catches light and reads as a hard edge.",
                    "Check the silhouette at a distance and the highlight close up.",
                ),
            ),
        ),
    },
    "mouth": {
        "ja": Lesson(
            "動く口まわり",
            "口が開閉しても唇と口角の形が保たれるようにする。",
            "口を動かすなら口を囲む輪を置く。遠景用の固定顔なら、まず形を少ない面で作る。",
            "開口部を囲む四角面の輪を重ねる。唇を曲げる位置に輪を置き、口角のつぶれを見る。",
            (
                Step(
                    "開口の輪郭",
                    "Circle / G / Proportional Editing",
                    "唇の境界と口角の位置を置く。",
                    "形を開いたとき左右の口角が飛ばないか。",
                ),
                Step(
                    "面の流れ",
                    "E / S / Edge Loop Select",
                    "外に向けて輪を伸ばし、唇と頬を接続する。",
                    "近接する輪が一箇所で極端に細くならないか。",
                ),
                Step(
                    "開閉で検証",
                    "Shape Keys / Wireframe",
                    "閉じた状態だけでは変形のつぶれが見えない。",
                    "Open で唇の厚みと口角の面がつぶれないか。",
                ),
            ),
        ),
        "en": Lesson(
            "A deforming mouth",
            "Keep lip volume and corner shape as the mouth opens.",
            "Use surrounding loops for a deforming mouth; a static distant face needs fewer faces.",
            "Wrap quads around the aperture and place rings where the lip needs to bend.",
            (
                Step(
                    "Place the aperture",
                    "Circle / G / Proportional Editing",
                    "Define the lip edge and corners.",
                    "Inspect whether the corners jump when the mouth opens.",
                ),
                Step(
                    "Flow into the cheek",
                    "E / S / Edge Loop Select",
                    "Extend concentric rings outwards.",
                    "Avoid rings collapsing into thin faces beside the corners.",
                ),
                Step(
                    "Test open and closed",
                    "Shape Keys / Wireframe",
                    "The closed pose hides deformation faults.",
                    "Set Open and inspect lip thickness and corner faces.",
                ),
            ),
        ),
    },
}


@dataclass(frozen=True)
class MeshFacts:
    faces: int
    quads: int
    boundary_edges: int
    edges_with_more_than_two_faces: int


def inspect_faces(faces: Iterable[Sequence[int]]) -> MeshFacts:
    uses: Counter[tuple[int, int]] = Counter()
    sizes = []
    for face in faces:
        vertices = tuple(face)
        if len(vertices) < 3 or len(vertices) != len(set(vertices)):
            raise ValueError("each face must contain at least three unique vertices")
        sizes.append(len(vertices))
        for a, b in zip(vertices, (*vertices[1:], vertices[0])):
            uses[min(a, b), max(a, b)] += 1
    return MeshFacts(
        len(sizes), sizes.count(4), sum(n == 1 for n in uses.values()), sum(n > 2 for n in uses.values())
    )


def lesson_text(lesson: Lesson) -> str:
    parts = [lesson.title, lesson.intent, lesson.choices, lesson.topology]
    parts.extend(
        f"{i}. {step.title}\n{step.tool}\n{step.reason}\n{step.check}"
        for i, step in enumerate(lesson.steps, 1)
    )
    return "\n\n".join(parts) + "\n"
