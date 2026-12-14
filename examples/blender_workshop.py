import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))

from blender_modeling_coach.addon import practice, register  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
register()
hair = practice(bpy.context, "hair", Vector((-1.6, 0, 0)))
armor = practice(bpy.context, "armor", Vector((0, 0, 0)))
mouth = practice(bpy.context, "mouth", Vector((1.6, 0, 0)))
assert hair.type == "CURVE" and len(armor.modifiers) == 2
assert mouth.data.shape_keys.key_blocks["Open"] is not None
assert bpy.ops.modeling_coach.wire() == {"FINISHED"} and not mouth.show_wire
mouth.data.shape_keys.key_blocks["Open"].value = 0.75

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_rotation = Vector((0, 1, -0.22)).to_track_quat("-Z", "Y")
            space.region_3d.view_location = (0, 0, 0.45)
            space.region_3d.view_distance = 6.8
            space.region_3d.view_perspective = "ORTHO"
            space.show_region_ui = True
            space.shading.color_type = "MATERIAL"

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
if len(argv) != 1:
    raise SystemExit("provide an output basename after --")
output = Path(argv[0]).resolve()
bpy.ops.wm.save_as_mainfile(filepath=str(output.with_suffix(".blend")))
bpy.ops.export_scene.gltf(filepath=str(output.with_suffix(".glb")), export_format="GLB", export_apply=True)
