"""Exercise the installed add-on and a saved Cel workbook using Blender --background."""

import sys
from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy

# Optional first argument is the unpacked ZIP's parent directory.
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
sys.path.insert(0, args[0] if args else str(Path(__file__).resolve().parents[1] / "src"))

from blender_modeling_coach import CONTROLS, register, unregister  # noqa: E402
from blender_modeling_coach.addon import controls  # noqa: E402


def render(scene, path):
    scene.render.resolution_percentage = 35
    scene.eevee.taa_render_samples = 4
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True, scene=scene.name)
    image = bpy.data.images.load(str(path), check_existing=False)
    width, height = image.size
    pixels = image.pixels[:]
    bpy.data.images.remove(image)
    return [
        tuple(
            v
            for y in range(height)
            for v in pixels[(y * width + side * width // 2) * 4 : (y * width + (side + 1) * width // 2) * 4]
        )
        for side in (0, 1)
    ]


def difference(a, b):
    return sum(abs(x - y) > 0.05 for x, y in zip(a, b))


def verify():
    register()
    window = bpy.context.window
    assert len(bpy.data.scenes) == 5 and len(bpy.data.texts) >= 11
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "study.png"
        for scene in list(bpy.data.scenes):
            window.scene = scene
            key = scene["mc_study"]
            assert scene.mc_settings.part == key, key
            assert len(controls(scene)) == len(CONTROLS[key])
            a, b = render(scene, path)
            assert difference(a, b) > 500
            for i, (spec, owner, prop) in enumerate(controls(scene)):
                assert isclose(getattr(owner, prop), spec.default, abs_tol=1e-5)
                assert bpy.ops.modeling_coach.adjust(index=i, choice="low") == {"FINISHED"}
                assert isclose(getattr(owner, prop), spec.low, abs_tol=1e-5)
                left, right = render(scene, path)
                changed = difference(right, b)
                print(key, spec.name, "changed channels", difference(left, a), changed)
                assert difference(left, a) < 100 and changed > 300
                assert bpy.ops.modeling_coach.adjust(index=i, choice="default") == {"FINISHED"}
                assert isclose(getattr(owner, prop), spec.default, abs_tol=1e-5)
            assert bpy.ops.modeling_coach.guide() == {"FINISHED"}
            assert bpy.ops.modeling_coach.practice() == {"FINISHED"} and window.scene == scene
    original = bpy.data.scenes.new("Unrelated work")
    window.scene = original
    engine = original.render.engine
    for part in CONTROLS:
        original.mc_settings.part = part
        original.mc_settings.language = "en"
        assert bpy.ops.modeling_coach.practice(fresh=True) == {"FINISHED"}
        assert window.scene != original and window.scene.mc_settings.language == "en"
        assert window.scene["mc_study"] == part and controls(window.scene)
        assert not original.objects and not original.camera and original.render.engine == engine
        window.scene = original
    unregister()
    print("All studies verified")


verify()
