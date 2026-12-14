from math import cos, pi, sin
from textwrap import wrap

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, PointerProperty
from bpy.types import Operator, Panel, PropertyGroup

from . import review_ui
from .lessons import LESSONS, PRACTICE, inspect_faces, lesson_text
from .look_lessons import CONTROLS, REFERENCES, SOURCES
from .studies import build_study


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


def _reset_step(settings, context):
    settings.step = 0


PARTS = (
    ("hair", "髪の形 / Hair", "Curved locks"),
    ("armor", "硬い殻 / Shell", "Rigid shell"),
    ("mouth", "動く口 / Mouth", "Deforming loops"),
    ("face", "顔の影 / Face", "Keep eyes readable"),
    ("band", "髪の光 / Hair shine", "Group locks with a highlight"),
    ("metal", "布と金属 / Materials", "Separate cloth and hardware"),
    ("outline", "輪郭線 / Line weight", "Separate the body from the background"),
    ("print", "網点 / Halftone", "Build midtones with dots"),
)


class MCSettings(PropertyGroup):
    language: EnumProperty(items=(("ja", "日本語", "Japanese"), ("en", "English", "English")))
    part: EnumProperty(items=PARTS, update=_reset_step)
    step: IntProperty(default=0, min=0, max=2)
    details: BoolProperty(default=False)
    sources: BoolProperty(default=False)


def controls(scene):
    """Return the live sockets/modifier for B even if the student selected another object."""
    part = scene.get("mc_study")
    if part not in CONTROLS:
        return []
    obj = next((item for item in scene.objects if item.get("mc_target") == "B"), None)
    if obj is None or obj.type != "MESH":
        return []
    result = []
    for spec in CONTROLS[part]:
        if spec.name == "Ink":
            mod = obj.modifiers.get("Ink")
            if not mod or mod.type != "SOLIDIFY":
                return []
            result.append((spec, mod, "thickness"))
        else:
            mat = obj.data.materials[0] if obj.data.materials else None
            tree = mat.node_tree if mat else None
            node = tree.nodes.get(spec.name) if tree else None
            if not node or node.type != "VALUE":
                return []
            result.append((spec, node.outputs[0], "default_value"))
    return result


def compare_view(space):
    space.region_3d.view_perspective = "CAMERA"
    space.region_3d.view_camera_zoom = 0
    space.region_3d.view_camera_offset = (0, 0)
    space.shading.type = "RENDERED"
    space.shading.use_scene_lights_render = True
    space.shading.use_scene_world_render = True
    space.overlay.show_overlays = False


class MC_OT_Compare(Operator):
    bl_idname = "modeling_coach.compare"
    bl_label = "Compare / 比較画面"
    bl_description = "Toggle between the rendered camera and an editable solid view"
    edit: BoolProperty(default=False)

    @classmethod
    def poll(cls, context):
        return context.area and context.area.type == "VIEW_3D" and context.scene.camera is not None

    def execute(self, context):
        space = context.space_data
        compare_view(space)
        if self.edit:
            space.shading.type = "SOLID"
            space.shading.color_type = "MATERIAL"
            space.overlay.show_overlays = True
        return {"FINISHED"}


class MC_OT_Adjust(Operator):
    bl_idname = "modeling_coach.adjust"
    bl_label = "Try value / 値を試す"
    bl_options = {"UNDO"}
    index: IntProperty(min=0)
    choice: EnumProperty(items=(("low", "First", ""), ("default", "Default", ""), ("high", "Second", "")))

    def execute(self, context):
        items = controls(context.scene)
        if self.index >= len(items):
            return {"CANCELLED"}
        spec, owner, prop = items[self.index]
        setattr(owner, prop, getattr(spec, self.choice))
        return {"FINISHED"}


class MC_OT_Practice(Operator):
    bl_idname = "modeling_coach.practice"
    bl_label = "Create Practice Object / 練習台を作る"
    bl_options = {"UNDO"}
    fresh: BoolProperty(default=False)

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and context.window is not None

    def execute(self, context):
        settings = context.scene.mc_settings
        part, lang = settings.part, settings.language
        if part in CONTROLS:
            study = (
                None
                if self.fresh
                else next((s for s in bpy.data.scenes if s.get("mc_study") == part and controls(s)), None)
            )
            if study is None:
                study = build_study(part)
            if context.scene.get("mc_study") in CONTROLS:
                settings.part = context.scene["mc_study"]
            if study.mc_settings.part != part:
                study.mc_settings.part = part
            study.mc_settings.language = lang
            context.window.scene = study
            if context.area and context.area.type == "VIEW_3D":
                compare_view(context.space_data)
        else:
            practice(context, part)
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
            context.area.spaces.active.show_word_wrap = True
        return {"FINISHED"}


class MC_OT_Wire(Operator):
    bl_idname = "modeling_coach.wire"
    bl_label = "Toggle Object Wire / 面を表示"

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.type in ("MESH", "CURVE")

    def execute(self, context):
        if context.area and context.area.type == "VIEW_3D":
            context.space_data.overlay.show_overlays = True
        context.object.show_wire = not context.object.show_wire
        return {"FINISHED"}


def paragraph(box, label, width, icon="NONE"):
    for i, line in enumerate(wrap(label, width=width)):
        box.label(text=line, icon=icon if i == 0 else "BLANK1")


def draw_comparison(layout, scene, ja, width):
    box = layout.box()
    box.label(text="左は見本・右を調整" if ja else "A · Reference    B · Edit")
    items = controls(scene)
    if not items:
        box.label(text="練習台を作り直してください" if ja else "Rebuild this study", icon="ERROR")
    for i, (spec, owner, prop) in enumerate(items):
        box.label(text=spec.ja if ja else spec.en)
        box.prop(owner, prop, text=spec.name)
        row = box.row(align=True)
        for choice in ("low", "default", "high"):
            label = ("初期値" if ja else "Reset") if choice == "default" else f"{getattr(spec, choice):g}"
            op = row.operator("modeling_coach.adjust", text=label)
            op.index, op.choice = i, choice
    box.operator(
        "modeling_coach.compare", text="比較画面に戻す" if ja else "Restore comparison", icon="CAMERA_DATA"
    )
    box.operator(
        "modeling_coach.compare", text="形を編集する表示" if ja else "Solid editing view", icon="MESH_DATA"
    ).edit = True
    box.operator(
        "modeling_coach.practice", text="別シーンに新規作成" if ja else "Create fresh copy"
    ).fresh = True


class MC_PT_Coach(Panel):
    bl_order = 1
    bl_label = "Modeling Coach"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Modeling Coach"

    def draw(self, context):
        layout = self.layout
        config = context.scene.mc_settings
        part, lang = config.part, config.language
        lesson = LESSONS[part][lang]
        ja = lang == "ja"
        width = max(
            10, int(context.region.width / context.preferences.system.ui_scale / (15 if ja else 8)) - 4
        )
        layout.prop(config, "language", text="Language")
        layout.prop(config, "part", text="目的" if ja else "Goal")
        paragraph(layout, lesson.intent, width, "INFO")
        layout.prop(
            config,
            "details",
            text="手法と面の流れ" if ja else "Method and topology",
            icon="TRIA_DOWN" if config.details else "TRIA_RIGHT",
            emboss=False,
        )
        if config.details:
            box = layout.box()
            paragraph(box, lesson.choices, width, "TOOL_SETTINGS")
            paragraph(box, lesson.topology, width, "MESH_GRID")
        if part in CONTROLS:
            if context.scene.get("mc_study") == part:
                draw_comparison(layout, context.scene, ja, width)
            else:
                layout.operator(
                    "modeling_coach.practice", text="比較シーンを開く" if ja else "Open comparison"
                )
        else:
            layout.operator(
                "modeling_coach.practice", text="練習台を作る" if ja else "Create practice object"
            )
        stage = lesson.steps[config.step]
        box = layout.box()
        row = box.row(align=True)
        for i in range(3):
            op = row.operator("wm.context_set_int", text=str(i + 1), depress=config.step == i)
            op.data_path = "scene.mc_settings.step"
            op.value = i
        paragraph(box, stage.title, width, "INFO")
        paragraph(box, stage.tool, width, "TOOL_SETTINGS")
        paragraph(box, stage.reason, width, "QUESTION")
        for action in PRACTICE[lesson.title][config.step]:
            paragraph(box, action, width, "RIGHTARROW")
        paragraph(box, stage.check, width, "CHECKMARK")
        if part in REFERENCES:
            layout.prop(
                config,
                "sources",
                text="観察資料を開く" if ja else "Reference prompts",
                icon="TRIA_DOWN" if config.sources else "TRIA_RIGHT",
                emboss=False,
            )
            if config.sources:
                for name, jp, en in REFERENCES[part]:
                    box = layout.box()
                    paragraph(box, jp if ja else en, width)
                    box.operator("wm.url_open", text=name, icon="URL").url = SOURCES[name]
        layout.operator("modeling_coach.guide", text="手順を読む" if ja else "Open full guide")
        layout.operator("modeling_coach.wire", text="ワイヤー表示切替" if ja else "Toggle wire")
        obj = context.object
        if obj is not None and obj.type == "MESH" and context.mode == "OBJECT":
            if len(obj.data.polygons) > 50000:
                layout.label(text=f"Faces {len(obj.data.polygons):,}")
                return
            facts = inspect_faces(face.vertices for face in obj.data.polygons)
            box = layout.box()
            box.label(text="Base mesh / 編集元")
            box.label(text=f"Faces {facts.faces} · Quads {facts.quads}")
            box.label(text=f"Boundary edges {facts.boundary_edges}")
            box.label(text=f"Edges shared by 3+ faces {facts.edges_with_more_than_two_faces}")


CLASSES = (MCSettings, MC_OT_Compare, MC_OT_Adjust, MC_OT_Practice, MC_OT_Guide, MC_OT_Wire, MC_PT_Coach)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.mc_settings = PointerProperty(type=MCSettings)
    review_ui.register()


def unregister():
    review_ui.unregister()
    del bpy.types.Scene.mc_settings
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
