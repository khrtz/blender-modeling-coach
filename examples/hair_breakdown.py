"""Render the actual cage, evaluated silhouette and final shader of the hair study."""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from blender_modeling_coach.studies import build_study, flat, hair, link, toon  # noqa: E402

scene = build_study("band")
bpy.context.window.scene = scene
scene.render.resolution_x = 1620
scene.render.resolution_y = 648
scene.camera.data.ortho_scale = 6.6
left, right = scene.collection.children
center = bpy.data.collections.new("Clay")
scene.collection.children.link(center)
hair(center, False)
clay = toon("Clay", [(0, "8798b3"), (0.14, "b5c5d9"), (0.6, "e0e5ee")])
wire = flat("222b50")
ring = flat("ed4933")
for col, offset in [(left, -2.18), (center, 0), (right, 2.18)]:
    for obj in list(col.objects):
        obj.location.x = offset
        if col == right:
            continue
        if not obj.name.startswith("Lock "):
            obj.hide_render = True
            continue
        obj.data.materials[0] = clay
        if col != left:
            continue
        obj.modifiers.clear()
        data = bpy.data.curves.new("Cage", "CURVE")
        data.dimensions = "3D"
        data.bevel_depth = 0.005
        data.bevel_resolution = 1
        data.materials.append(wire)
        data.materials.append(ring)
        for edge in obj.data.edges:
            a, b = edge.vertices
            spline = data.splines.new("POLY")
            spline.points.add(1)
            spline.material_index = int(a // 12 == b // 12 == 3)
            for i, idx in enumerate((a, b)):
                spline.points[i].co = (*obj.data.vertices[idx].co, 1)
                spline.points[i].radius = 2 if spline.material_index else 1
        link(col, "Edges", data).location.x = offset
scene.render.filepath = str(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
bpy.ops.render.render(write_still=True, scene=scene.name)
