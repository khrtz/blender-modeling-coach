from math import cos, pi, sin
from textwrap import wrap

import bpy
from bpy.props import EnumProperty, IntProperty, PointerProperty
from bpy.types import Operator, Panel, PropertyGroup

from .lessons import LESSONS, PRACTICE, inspect_faces, lesson_text


def _material(name, rgb):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*rgb, 1)
    material.use_nodes = True
    material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*rgb, 1)
    return material


def _mesh(collection, name, vertices, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    return obj


def _hair(collection, origin):
    data = bpy.data.curves.new("Edit these five control points", "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 12
    data.bevel_depth = 0.135
    data.bevel_resolution = 3
    data.use_fill_caps = True
    spline = data.splines.new("BEZIER")
    coords = [
        (-0.42, 0, 0.73),
        (-0.12, -0.09, 0.8),
        (0.34, -0.15, 0.41),
        (0.22, -0.14, 0.05),
        (-0.03, -0.12, -0.26),
    ]
    spline.bezier_points.add(len(coords) - 1)
    for point, xyz, radius in zip(spline.bezier_points, coords, [0.42, 1, 0.94, 0.52, 0.08]):
        point.co = xyz
        point.radius = radius
        point.handle_right_type = point.handle_left_type = "AUTO"
    curve = bpy.data.objects.new("01 Editable hair guide", data)
    curve.location = origin
    curve.data.materials.append(_material("Copper lock", (0.33, 0.11, 0.065)))
    collection.objects.link(curve)
    return curve


def _armor(collection, origin):
    vertices = [
        ((x - 2) * 0.29, (i - 1) * 0.24, 0.62 - 0.10 * abs(x - 2) ** 1.5 - 0.14 * abs(i - 1))
        for i in range(3)
        for x in range(5)
    ]
    faces = [(a, a + 1, a + 6, a + 5) for i in range(2) for j in range(4) for a in [i * 5 + j]]
    obj = _mesh(collection, "02 Shoulder surface cage", vertices, faces)
    obj.location = origin
    obj.show_wire = True
    obj.data.materials.append(_material("Teal steel", (0.15, 0.34, 0.35)))
    thick = obj.modifiers.new("Step 2 — separate thickness", "SOLIDIFY")
    thick.thickness = 0.085
    bevel = obj.modifiers.new("Step 3 — light-catching rim", "BEVEL")
    bevel.width = 0.025
    bevel.segments = 2
    return obj


def _mouth(collection, origin):
    count = 16
    sizes = ((0.25, 0.044), (0.31, 0.10), (0.43, 0.20), (0.55, 0.30))
    vertices = []
    for r, (width, height) in enumerate(sizes):
        for i in range(count):
            angle = 2 * pi * i / count
            vertices.append((width * cos(angle), 0.022 * r, height * sin(angle) + 0.38))
    faces = []
    for r in range(len(sizes) - 1):
        for i in range(count):
            j = (i + 1) % count
            faces.append((r * count + i, r * count + j, (r + 1) * count + j, (r + 1) * count + i))
    obj = _mesh(collection, "03 Mouth loops with editable Open shape", vertices, faces)
    obj.location = origin
    obj.show_wire = True
    obj.data.materials.append(_material("Muted coral", (0.52, 0.21, 0.19)))
    obj.shape_key_add(name="Basis")
    open_key = obj.shape_key_add(name="Open")
    for i, point in enumerate(open_key.data):
        r, j = divmod(i, count)
        point.co.z += sin(2 * pi * j / count) * (0.12 - 0.022 * r)
    return obj


def practice(context, part, origin=None):
    collection = bpy.data.collections.new(f"Modeling Practice · {part.title()}")
    context.scene.collection.children.link(collection)
    maker = {"hair": _hair, "armor": _armor, "mouth": _mouth}[part]
    obj = maker(collection, origin if origin is not None else context.scene.cursor.location.copy())
    for selected in context.selected_objects:
        selected.select_set(False)
    obj.select_set(True)
    context.view_layer.objects.active = obj
    return obj


class MCSettings(PropertyGroup):
    language: EnumProperty(items=(("ja", "日本語", "Japanese"), ("en", "English", "English")))
    part: EnumProperty(
        items=(
            ("hair", "髪 / Hair", "Curved locks"),
            ("armor", "鎧 / Armor", "Rigid shell"),
            ("mouth", "口 / Mouth", "Deforming loops"),
        )
    )
    step: IntProperty(default=0, min=0, max=2)


class MC_OT_Practice(Operator):
    bl_idname = "modeling_coach.practice"
    bl_label = "Create Practice Object / 練習台を作る"
    bl_options = {"UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT"

    def execute(self, context):
        practice(context, context.scene.mc_settings.part)
        return {"FINISHED"}


class MC_OT_Guide(Operator):
    bl_idname = "modeling_coach.guide"
    bl_label = "Open Full Guide / 手順を読む"

    def execute(self, context):
        settings = context.scene.mc_settings
        lesson = LESSONS[settings.part][settings.language]
        text = bpy.data.texts.new(f"Modeling Coach · {lesson.title}")
        text.write(lesson_text(lesson))
        text.cursor_set(0)
        if context.area:
            context.area.type = "TEXT_EDITOR"
            context.area.spaces.active.text = text
        return {"FINISHED"}


class MC_OT_Wire(Operator):
    bl_idname = "modeling_coach.wire"
    bl_label = "Toggle Object Wire / 面を表示"

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.type in ("MESH", "CURVE")

    def execute(self, context):
        context.object.show_wire = not context.object.show_wire
        return {"FINISHED"}


class MC_PT_Coach(Panel):
    bl_label = "Modeling Coach"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Modeling Coach"

    def draw(self, context):
        layout = self.layout
        config = context.scene.mc_settings
        layout.prop(config, "language", text="Language")
        layout.prop(config, "part", text="Part / 部位")
        layout.operator("modeling_coach.practice")
        layout.operator("modeling_coach.guide")
        lesson = LESSONS[config.part][config.language]
        stage = lesson.steps[config.step]
        box = layout.box()
        box.prop(config, "step", text="Step (0–2)")
        box.label(text=stage.title, icon="INFO")
        width = 19 if config.language == "ja" else 28
        for label, icon in (
            (stage.tool, "TOOL_SETTINGS"),
            (stage.reason, "QUESTION"),
            (PRACTICE[lesson.title][config.step][0], "RIGHTARROW"),
            (stage.check, "CHECKMARK"),
        ):
            for i, line in enumerate(wrap(label, width=width)):
                box.label(text=line, icon=icon if i == 0 else "BLANK1")
        layout.operator("modeling_coach.wire")
        obj = context.object
        if obj is not None and obj.type == "MESH" and context.mode == "OBJECT":
            facts = inspect_faces(face.vertices for face in obj.data.polygons)
            box = layout.box()
            box.label(text="Base mesh / 編集元")
            box.label(text=f"Faces {facts.faces} · Quads {facts.quads}")
            box.label(text=f"Boundary edges {facts.boundary_edges}")
            box.label(text=f"Edges shared by 3+ faces {facts.edges_with_more_than_two_faces}")


CLASSES = (MCSettings, MC_OT_Practice, MC_OT_Guide, MC_OT_Wire, MC_PT_Coach)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.mc_settings = PointerProperty(type=MCSettings)


def unregister():
    del bpy.types.Scene.mc_settings
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
