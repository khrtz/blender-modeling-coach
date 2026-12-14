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
from blender_modeling_coach.studies import flat, link, rings, star, toon  # noqa: E402


def reference(out, profile, source):
    """Separate front render with a wider belly. Load and pack only this original PNG."""
    scene = bpy.data.scenes.new("Target")
    scene.render.engine = "BLENDER_EEVEE" if bpy.app.version >= (5, 0, 0) else "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "Standard"
    scene.eevee.taa_render_samples = 12
    scene.render.resolution_x = scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    col = scene.collection
    scene.camera = link(col, "Front", bpy.data.cameras.new("Target camera"))
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 2.94
    scene.camera.location = (0, -8, 0)
    scene.camera.rotation_euler = Vector((0, 1, 0)).to_track_quat("-Z", "Y").to_euler()
    target = rings(
        col,
        "Reference",
        [(0, 0, z, w * (1.20 if -0.8 < z < 0.4 else 1), w) for z, w in profile],
        toon("Ocean", [(0, "243561"), (0.14, "236887"), (0.38, "32bfbb"), (0.83, "9bf7e0")]),
        16,
    )
    gold = toon("Brass", [(0, "923f44"), (0.12, "dd7e36"), (0.36, "ffca5c"), (0.79, "fff1bd")])
    target.data.materials.append(gold)
    target.data.materials.append(toon("Wood", [(0, "502345"), (0.2, "b4503a"), (0.63, "ff8658")]))
    for a, b in zip(target.data.polygons, source.data.polygons):
        a.material_index = b.material_index
    star(col, 0, -0.91, -0.12, 0.29, flat("ffe7a5"))
    star(col, 0.35, -0.91, 0.11, 0.08, flat("fff7c9"))
    path = out / "bottle-reference.png"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True, scene=scene.name)
    bpy.data.scenes.remove(scene)
    image = bpy.data.images.load(str(path))
    image.name = "Coach · Bottle"
    image.pack()
    image.filepath = "//bottle-reference.png"
    image.use_fake_user = True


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
    reference(out, profile, obj)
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
