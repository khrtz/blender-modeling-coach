"""Build isolated, editable before/after scenes. Never copy user modifiers, drivers, or scripts."""

import bmesh
import bpy
from mathutils import Vector

from .plans import trial
from .review import Mesh, bounds, inspect_mesh


def _copy(col, mesh, center, offset, name):
    data = bpy.data.meshes.new(name)
    data.from_pydata(mesh.points, mesh.edges, mesh.faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    col.objects.link(obj)
    obj.location = (offset - center[0], -center[1], -center[2])
    obj.color = (0.38, 0.57, 0.73, 1)
    return obj


def _reorient(data):
    bm = bmesh.new()
    try:
        bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(data)
        data.update()
    finally:
        bm.free()


def is_winding(review, target):
    return (
        target.kind == "winding"
        and not review.summary["open_edges"]
        and not any(k in review.summary["observations"] for k in ("overlap", "collapsed"))
    )


def comparison(source, mesh, review, row, language):
    """Two independent local-space base meshes. B has a trial shape key or reoriented faces."""
    target = review.targets[row["target"]]
    fix = is_winding(review, target)
    if mesh.fingerprint() != review.fingerprint:
        raise ValueError("Recheck the mesh / 再検査してください")
    plan = None if fix else trial(mesh, review, row)
    bb = bounds(mesh.points)
    center = [(a + b) / 2 for a, b in bb]
    width, depth, height = (b - a for a, b in bb)
    size = max(width, depth, height)
    offset = 0.59 * max(width, 0.52 * size)
    scene = bpy.data.scenes.new("Coach · A + B")
    try:
        scene["mc_original_scene"] = source
        scene["mc_span"] = max(2 * offset + width, 1.6 * height, depth)
        scene["mc_winding"] = fix
        scene.mc_settings.language = language
        col = scene.collection
        a = _copy(col, mesh, center, -offset, "A · Original")
        b = _copy(col, mesh, center, offset, "B · Trial")
        a["mc_side"] = "A"
        b["mc_side"] = "B"
        if fix:
            _reorient(b.data)
            updated = Mesh(mesh.points, mesh.edges, tuple(tuple(f.vertices) for f in b.data.polygons))
            left = review.summary["observations"]["winding"]
            right = inspect_mesh(updated).summary["observations"].get("winding", 0)
            scene["mc_change"] = ("向きの不一致" if language == "ja" else "Winding") + f"  {left} → {right}"
        else:
            scene["mc_change"] = plan.metric(language)
            b.shape_key_add(name="Basis")
            key = b.shape_key_add(name="Proposal")
            for i in target.vertices:
                key.data[i].co = plan.points[i]
            key.value = 1.0
            b.active_shape_key_index = 1
        for obj in (a, b):
            group = obj.vertex_groups.new(name="Review · " + target.code)
            group.add(list(target.vertices), 1.0, "REPLACE")
        layer = scene.view_layers[0]
        layer.update()
        layer.objects.active = b
        b.select_set(True, view_layer=layer)
        return scene
    except Exception:
        bpy.data.scenes.remove(scene)
        raise


def show_pair(space, scene):
    view = space.region_3d
    # Preserve just the viewport state changed by this command, including camera framing.
    scene["mc_view"] = {
        "rotation": list(view.view_rotation),
        "center": list(view.view_location),
        "distance": view.view_distance,
        "projection": view.view_perspective,
        "shading": space.shading.type,
        "colors": space.shading.color_type,
        "overlays": space.overlay.show_overlays,
        "orientation": space.overlay.show_face_orientation,
        "floor": space.overlay.show_floor,
        "outline": space.overlay.show_outline_selected,
    }
    view.view_rotation = Vector((0, 1, 0)).to_track_quat("-Z", "Y")
    view.view_perspective = "ORTHO"
    view.view_location = (0, 0, 0)
    view.view_distance = scene["mc_span"] * 1.26
    space.shading.type = "SOLID"
    space.shading.color_type = "OBJECT"
    space.overlay.show_overlays = True
    space.overlay.show_floor = False
    space.overlay.show_outline_selected = False
    space.overlay.show_face_orientation = scene["mc_winding"]


def restore_view(space, state):
    view = space.region_3d
    view.view_rotation = state["rotation"]
    view.view_location = state["center"]
    view.view_distance = state["distance"]
    view.view_perspective = state["projection"]
    space.shading.type = state["shading"]
    space.shading.color_type = state["colors"]
    space.overlay.show_overlays = state["overlays"]
    space.overlay.show_face_orientation = state["orientation"]
    space.overlay.show_floor = state["floor"]
    space.overlay.show_outline_selected = state["outline"]


class MC_OT_Return(bpy.types.Operator):
    bl_idname = "modeling_coach.return_to_source"
    bl_label = "制作シーンに戻る / Back to source"

    def execute(self, context):
        scene = context.scene
        source = scene.get("mc_original_scene")
        if not isinstance(source, bpy.types.Scene):
            return {"CANCELLED"}
        context.window.scene = source
        if context.area and context.area.type == "VIEW_3D" and "mc_view" in scene:
            restore_view(context.space_data, scene["mc_view"])
        return {"FINISHED"}


def draw_pair(layout, scene, ja):
    box = layout.box()
    box.label(text="左が元の形・右が修正案" if ja else "A · Original    B · Trial")
    box.label(text=scene["mc_change"])
    for obj in scene.objects:
        if obj.get("mc_side") == "B" and obj.type == "MESH" and obj.data.shape_keys:
            key = obj.data.shape_keys.key_blocks.get("Proposal")
            if key:
                box.prop(key, "value", text="変更量" if ja else "Amount", slider=True)
                row = box.row(align=True)
                for label, value in (("A · 0%", 0.0), ("B · 100%", 1.0)):
                    op = row.operator("modeling_coach.mix", text=label)
                    op.amount = value
        if obj.get("mc_side") in {"A", "B"}:
            box.prop(obj, "show_wire", text=obj.name + " · Wire")
    box.operator("modeling_coach.return_to_source", text="制作シーンに戻る" if ja else "Back to source")


class MC_OT_Mix(bpy.types.Operator):
    bl_idname = "modeling_coach.mix"
    bl_label = "Compare / 比較"
    bl_options = {"UNDO"}
    amount: bpy.props.FloatProperty(min=0, max=1)

    def execute(self, context):
        if not context.scene.get("mc_original_scene"):
            return {"CANCELLED"}
        for obj in context.scene.objects:
            if obj.get("mc_side") == "B" and obj.type == "MESH" and obj.data.shape_keys:
                key = obj.data.shape_keys.key_blocks.get("Proposal")
                if key:
                    key.value = self.amount
                    return {"FINISHED"}
        return {"CANCELLED"}
