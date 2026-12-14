from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from .look_lessons import REFERENCES, SOURCES, add_studies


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


PRACTICE = {
    "前髪・横髪": (
        (
            "曲線を選択し、Tab で編集モード。根元・中間・毛先の点を一つずつ G で動かす。",
            "テンキー1と3を切り替え、正面と横で流れを確かめる。",
        ),
        (
            "緑のカーブアイコン → Geometry → Bevel → Depth で房全体の太さを変える。",
            "編集モードで毛先の点だけを選び、Alt+S でその点の半径を小さくする。",
        ),
        (
            "オブジェクトモードで Shift+D、Esc の順に押し、同じ位置にコピーを置く。",
            "コピーだけを Object → Convert → Mesh。面表示をオンにし、曲がり部の断面の輪を見比べる。",
        ),
    ),
    "Bangs and side locks": (
        (
            "Select the curve, press Tab, and move a root, bend, or tip point with G.",
            "Switch between Numpad 1 and 3 to inspect the path from the front and side.",
        ),
        (
            "In Curve Data Properties use Geometry > Bevel > Depth to change the full lock width.",
            "In Edit Mode select the tip and press Alt+S to reduce that point's radius.",
        ),
        (
            "In Object Mode use Shift+D, then Esc, to keep a copy in the same position.",
            "Convert only the copy with Object > Convert > Mesh and toggle its wire to inspect rings.",
        ),
    ),
    "硬い肩当て": (
        (
            "レンチのモディファイア設定で、Solidify と Bevel の画面アイコンを切る。",
            "Tab、2 で辺選択。外周の辺を選んで E で面を増やし、G で輪郭を合わせる。",
        ),
        (
            "Tab でオブジェクトモードに戻して、Solidify の画面アイコンだけをオン。",
            "Thickness を少しずつ上げ、内側と外側の変化を横から見る。",
        ),
        (
            "Solidify の下にある Bevel の画面アイコンをオン。",
            "Amount と Segments を一つずつ変え、輪郭を保ちながら縁に光が出る範囲を探す。",
        ),
    ),
    "Rigid shoulder shell": (
        (
            "In Modifier Properties turn off the Solidify and Bevel viewport icons.",
            "Press Tab then 2 for edge select. Pick an outer edge, press E, and adjust the outline with G.",
        ),
        (
            "Return to Object Mode and enable only the Solidify viewport icon.",
            "Raise Thickness gradually and inspect both sides of the rim from the side.",
        ),
        (
            "Enable the Bevel viewport icon beneath Solidify in the modifier stack.",
            "Change Amount and Segments separately, preserving the silhouette while picking up a highlight.",
        ),
    ),
    "動く口まわり": (
        (
            "テンキー1で正面。Tab、2 で辺選択にして、口の穴を囲む内側の輪を見つける。",
            "口角を一つだけ調べるときは 1 で頂点選択にして、その位置を確認する。",
        ),
        (
            "2 で辺選択に戻し、輪の辺を Alt+左クリックして連続する辺を観察する。",
            "唇の内側から頬に向かって、輪の間隔がどう変わるかをたどる。",
        ),
        (
            "Tab でオブジェクトモード。緑の三角形 → Shape Keys → Open を選ぶ。",
            "Value を 0 と 1 で往復し、面表示をオンにしたまま口角と唇の周囲を観察する。",
        ),
    ),
    "A deforming mouth": (
        (
            "Use Numpad 1, then Tab and 2 for edge select. Locate the innermost ring around the opening.",
            "Press 1 for vertex select if you want to inspect a single corner.",
        ),
        (
            "Return to edge select with 2 and Alt-click an edge to follow a loop.",
            "Trace how ring spacing changes from the lip edge out into the cheek.",
        ),
        (
            "In Object Mode open Object Data Properties > Shape Keys and select Open.",
            "Alternate Value between 0 and 1 with the wire visible and watch the corners and lip rings.",
        ),
    ),
}


add_studies(LESSONS, PRACTICE, Lesson, Step)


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
    for i, step in enumerate(lesson.steps):
        actions = "\n".join(f"  {j}. {action}" for j, action in enumerate(PRACTICE[lesson.title][i], 1))
        parts.append(f"{i + 1}. {step.title}\n{step.tool}\n{step.reason}\n{actions}\n{step.check}")
    for part, refs in REFERENCES.items():
        for lang, candidate in LESSONS[part].items():
            if candidate == lesson:
                parts.append("観察資料" if lang == "ja" else "Observation prompts")
                parts.extend(
                    f"{name} · {ja if lang == 'ja' else en}\n{SOURCES[name]}" for name, ja, en in refs
                )
    return "\n\n".join(parts) + "\n"
