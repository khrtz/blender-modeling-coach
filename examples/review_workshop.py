"""Build a closed prop with one intentionally reversed quad and its three-view study."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from blender_modeling_coach import register  # noqa: E402
from blender_modeling_coach.review import inspect_mesh  # noqa: E402
from blender_modeling_coach.review_ui import snapshot  # noqa: E402
from blender_modeling_coach.review_worker import project  # noqa: E402
from blender_modeling_coach.studies import flat, rings  # noqa: E402


def main():
    out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    out.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    register()
    profile = [
        (-1.25, 0.53),
        (-1.20, 0.58),
        (-1.1, 0.58),
        (-1.06, 0.52),
        (-1.00, 0.50),
        (-0.84, 0.66),
        (-0.50, 0.81),
        (-0.18, 0.84),
        (0.20, 0.77),
        (0.42, 0.56),
        (0.55, 0.32),
        (0.70, 0.27),
        (0.82, 0.27),
        (0.87, 0.36),
        (0.99, 0.36),
        (1.03, 0.29),
        (1.04, 0.23),
        (1.22, 0.25),
        (1.26, 0.21),
    ]
    obj = rings(
        bpy.context.scene.collection,
        "01 · Potion bottle",
        [(0, 0, z, w, w) for z, w in profile],
        flat("489aab"),
        16,
    )
    obj.data.materials.append(flat("e7b25b"))
    obj.data.materials.append(flat("98543b"))
    for poly in obj.data.polygons:
        row = poly.index // 16
        if row in (0, 1, 2, 5, 12, 13, 14):
            poly.material_index = 1
        elif row >= 16 and poly.index != len(obj.data.polygons) - 2:
            poly.material_index = 2
    obj.data.polygons[7 * 16 + 12].flip()
    obj.data.update()
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.show_wire = True
    mesh = snapshot(obj)
    report = inspect_mesh(mesh, "closed")
    assert report.summary["observations"] == {"winding": 4}
    obj.data.calc_loop_triangles()
    preview = project(
        mesh.points,
        [tuple(t.vertices) for t in obj.data.loop_triangles],
        highlight=report.targets["T1"].vertices,
    )
    (out / "review.png").write_bytes(preview)
    for area in bpy.context.window.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_rotation = Vector((-0.32, 1, -0.18)).to_track_quat("-Z", "Y")
            space.region_3d.view_perspective = "ORTHO"
            space.region_3d.view_distance = 4.8
            space.show_region_ui = True
            space.shading.color_type = "MATERIAL"
            space.overlay.show_floor = False
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "review-practice.blend"), compress=True)


main()
