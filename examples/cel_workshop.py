"""Build a five-scene workbook and render PNGs with Blender in background mode."""

import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from blender_modeling_coach import CONTROLS, LESSONS, register  # noqa: E402
from blender_modeling_coach.addon import compare_view, controls  # noqa: E402
from blender_modeling_coach.lessons import lesson_text  # noqa: E402
from blender_modeling_coach.studies import build_study  # noqa: E402


def note(name, body):
    text = bpy.data.texts.new(name)
    text.write(body)
    text.cursor_set(0)
    text.use_fake_user = True
    return text


def main():
    dest = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    register()
    window = bpy.context.window
    blank = window.scene
    first = None
    for key in CONTROLS:
        scene = build_study(key)
        scene.mc_settings.part = key
        assert len(controls(scene)) == len(CONTROLS[key])
        if first is None:
            first = scene
        window.scene = scene
        for lang in ("ja", "en"):
            note(f"{scene.name} · {lang}", lesson_text(LESSONS[key][lang]))
        scene.render.filepath = str(dest / (key + ".png"))
        bpy.ops.render.render(write_still=True, scene=scene.name)
        scene.render.filepath = "//renders/" + key + "_"
    window.scene = first
    bpy.data.scenes.remove(blank)
    note(
        "00 · Start",
        """Modeling Coach  /  Cel studies
Z → レンダー または F12
Z → Rendered or F12

上部のシーン名で課題を選択。
N → Modeling Coach で右側を調整。
アドオンなしでも各課題のテキストを選び、右の形のマテリアルを編集できます。
緑色の値ノードを変更。輪郭だけは胴の Ink モディファイアの厚みを変更します。

Choose a scene at the top. N → Modeling Coach adjusts the right model.
Without the add-on, select a lesson text and edit the turquoise Value nodes
on B, or the body's Ink modifier thickness for Outline.
""",
    )
    for area in window.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            compare_view(space)
            space.show_region_ui = True
    bpy.ops.wm.save_as_mainfile(filepath=str(dest / "cel-look-workshop.blend"), compress=True)


if __name__ == "__main__":
    main()
