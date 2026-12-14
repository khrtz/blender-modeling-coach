"""Blender bridge. Only the main thread reads bpy and changes selection."""

import base64
import json
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from textwrap import wrap

import bmesh
import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, PointerProperty, StringProperty
from bpy.types import Operator, Panel, PropertyGroup

from . import preview
from .plans import instruction
from .projection import thumbnail
from .review import GUIDES, Mesh, Review, ai_evidence, inspect_mesh
from .review_worker import MODELS, VISION, checked
from .silhouette import ROWS, alpha_profile, match_front


class MCReviewOptions(PropertyGroup):
    cpu: BoolProperty(default=False)
    scope: EnumProperty(
        items=(
            ("auto", "自動 / Auto", ""),
            ("form", "形・比率 / Form", "Shape, proportion and silhouette"),
            ("repair", "面の問題 / Repair", "Measured topology problems only"),
        )
    )
    axis: EnumProperty(
        items=(
            ("any", "おまかせ / Auto", ""),
            ("width", "幅 / Width", ""),
            ("depth", "奥行き / Depth", ""),
            ("height", "高さ / Height", ""),
            ("shift", "位置 / Position", ""),
        )
    )
    measure: BoolProperty(default=False, options={"SKIP_SAVE"})
    reference: PointerProperty(type=bpy.types.Image, options={"SKIP_SAVE"})
    with_reference: BoolProperty(default=False, options={"SKIP_SAVE"})
    goal: StringProperty(name="Goal", maxlen=400, options={"SKIP_SAVE"})
    mode: EnumProperty(
        items=(
            ("general", "一般 / General", ""),
            ("closed", "閉じた立体 / Closed", ""),
            ("deform", "表情・関節 / Deform", ""),
            ("hair", "毛束 / Hair", ""),
        )
    )
    model: EnumProperty(items=tuple((name, name, "Local Ollama") for name in MODELS))


@dataclass
class Result:
    identity: tuple
    review: Review
    lang: str
    mode: str
    goal: str
    model: str
    scope: str
    reference: bool = False
    delta: list = field(default_factory=list)
    advice: list = field(default_factory=list)
    status: str = ""
    targets: list = field(default_factory=list)
    widths: list = field(default_factory=list)


@dataclass
class Job:
    folder: tempfile.TemporaryDirectory
    process: subprocess.Popen
    started: float


RESULT = None
JOB = None


def identity(obj):
    return (obj.as_pointer(), obj.data.as_pointer(), obj.name_full)


def valid_object(context):
    obj = context.active_object
    return (
        obj is not None
        and obj.type == "MESH"
        and obj.select_get()
        and context.mode in {"OBJECT", "EDIT_MESH"}
        and (context.mode == "OBJECT" or len(context.objects_in_mode) == 1)
    )


def snapshot(obj):
    if obj.mode == "EDIT":
        obj.update_from_editmode()
    data = obj.data
    if max(len(data.vertices), len(data.polygons), len(data.edges)) > 250000:
        raise ValueError("250k limit per element type / パーツに分けて検査してください")
    return Mesh(
        tuple(tuple(p.co) for p in data.vertices),
        tuple(tuple(e.vertices) for e in data.edges),
        tuple(tuple(f.vertices) for f in data.polygons),
    )


def unchanged(obj, result):
    return identity(obj) == result.identity and snapshot(obj).fingerprint() == result.review.fingerprint


def reference_image(image, measure=False):
    """Only a single user-selected Blender still. Never read a path or include its metadata."""
    import numpy as np

    if not image or image.source not in {"FILE", "GENERATED"} or image.type != "IMAGE":
        raise ValueError("Select a still image / 静止画を選んでください")
    width, height = image.size
    if width <= 0 or height <= 0 or width * height > 16777216 or len(image.pixels) != 4 * width * height:
        raise ValueError("Use a loaded RGBA still up to 16 MP / 画像を16MP以下で読み込んでください")
    pixels = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    image_data = base64.b64encode(thumbnail(pixels, width, height)).decode("ascii")
    return image_data, alpha_profile(pixels, width, height) if measure else None


def analyze(context, with_ai):
    global RESULT
    obj = context.active_object
    opts = context.window_manager.mc_review
    lang = context.scene.mc_settings.language
    mesh = snapshot(obj)
    focus = ()
    if obj.mode == "EDIT":
        focus = tuple(v.index for v in obj.data.vertices if v.select and not v.hide)
        if len(focus) == len(mesh.points):
            focus = ()
    review = inspect_mesh(mesh, opts.mode, lang, focus)
    delta = []
    if RESULT and RESULT.identity == identity(obj) and RESULT.mode == opts.mode:
        before = RESULT.review.summary["observations"]
        after = review.summary["observations"]
        for key, (title, _, _) in GUIDES.items():
            if before.get(key, 0) != after.get(key, 0):
                delta.append(f"{title[lang != 'ja']}   {before.get(key, 0)} → {after.get(key, 0)}")
    reference = bool(with_ai and opts.model == VISION and opts.with_reference)
    RESULT = Result(
        identity(obj),
        review,
        lang,
        opts.mode,
        opts.goal,
        opts.model if with_ai else "",
        opts.scope,
        reference,
        delta,
    )
    if with_ai:
        packet = {"model": opts.model, "goal": opts.goal, "language": lang, "cpu": opts.cpu}
        matches = None
        if reference:
            image, profile = reference_image(opts.reference, opts.measure and opts.scope == "form")
            packet["reference"] = image
            if profile:
                current, matches = match_front(mesh, review, profile)
                RESULT.widths = list(zip(current, profile))
        evidence = ai_evidence(review, opts.scope, opts.axis, matches)
        if not evidence["targets"]:
            RESULT.status = (
                "matched" if matches is not None else "clean" if opts.scope == "repair" else "axis"
            )
            return
        RESULT.targets = evidence["targets"]
        packet["review"] = evidence
        if opts.model == VISION:
            obj.data.calc_loop_triangles()
            packet["projection"] = {
                "points": mesh.points,
                "highlight": focus,
                "triangles": [tuple(t.vertices) for t in obj.data.loop_triangles],
            }
        start(packet)


def start(packet):
    global JOB
    folder = tempfile.TemporaryDirectory(prefix="modeling-coach-")
    path = Path(folder.name)
    try:
        (path / "in.json").write_text(json.dumps(packet), encoding="utf8")
        process = subprocess.Popen(
            [
                sys.executable,
                "-I",
                str(Path(__file__).with_name("review_worker.py")),
                str(path / "in.json"),
                str(path / "out.json"),
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except OSError:
        folder.cleanup()
        RESULT.status = "launch"
        return
    JOB = Job(folder, process, time.monotonic())
    if not bpy.app.timers.is_registered(poll_job):
        bpy.app.timers.register(poll_job, first_interval=0.3)


def redraw():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


def finish_job():
    global JOB
    if JOB:
        if JOB.process.poll() is None:
            JOB.process.kill()
        JOB.process.wait()
        JOB.folder.cleanup()
        JOB = None


def poll_job():
    if not JOB:
        return None
    if JOB.process.poll() is None:
        if time.monotonic() - JOB.started < 420:
            return 0.35
        RESULT.status = "timeout"
    else:
        try:
            data = json.loads((Path(JOB.folder.name) / "out.json").read_text(encoding="utf8"))
            if "error" in data:
                RESULT.status = data["error"]
            else:
                RESULT.advice = checked(data, RESULT.targets)
        except (OSError, ValueError, TypeError, KeyError):
            RESULT.status = "format"
    finish_job()
    redraw()
    return None


@persistent
def clear(_=None):
    global RESULT
    if bpy.app.timers.is_registered(poll_job):
        bpy.app.timers.unregister(poll_job)
    finish_job()
    RESULT = None


class MC_OT_Inspect(Operator):
    bl_idname = "modeling_coach.inspect"
    bl_label = "Inspect base mesh / 編集元を検査"
    operation: EnumProperty(items=(("check", "Check", ""), ("ai", "Local AI", "")))

    @classmethod
    def poll(cls, context):
        return JOB is None and valid_object(context)

    def execute(self, context):
        try:
            analyze(context, self.operation == "ai")
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class MC_OT_CancelReview(Operator):
    bl_idname = "modeling_coach.cancel_review"
    bl_label = "Stop / 中止"

    def execute(self, context):
        if JOB:
            finish_job()
            RESULT.status = "stopped"
        return {"FINISHED"}


class MC_OT_Focus(Operator):
    bl_idname = "modeling_coach.focus"
    bl_label = "Select vertices / 指摘箇所を選択"
    bl_options = {"UNDO"}
    target: StringProperty()

    @classmethod
    def poll(cls, context):
        return valid_object(context) and RESULT is not None

    def execute(self, context):
        obj = context.active_object
        try:
            same = unchanged(obj, RESULT)
        except ValueError:
            same = False
        if not same or self.target not in RESULT.review.targets:
            self.report({"WARNING"}, "Geometry changed. Recheck / 形が変わりました。再検査してください")
            return {"CANCELLED"}
        ids = RESULT.review.targets[self.target].vertices
        if obj.mode == "OBJECT":
            if not obj.data.is_editable or not obj.is_editable:
                self.report({"WARNING"}, "Read-only mesh / 読み取り専用です")
                return {"CANCELLED"}
            for other in context.selected_objects:
                if other != obj:
                    other.select_set(False)
            bpy.ops.object.mode_set(mode="EDIT")
        bm = bmesh.from_edit_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        if any(bm.verts[i].hide for i in ids):
            self.report({"WARNING"}, "Hidden vertices. Reveal with Alt+H / Alt+H で再表示してください")
            return {"CANCELLED"}
        context.tool_settings.mesh_select_mode = (True, False, False)
        bpy.ops.mesh.select_all(action="DESELECT")
        bm = bmesh.from_edit_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        for index in ids:
            bm.verts[index].select_set(True)
        bm.select_flush_mode()
        bmesh.update_edit_mesh(obj.data, loop_triangles=False, destructive=False)
        if context.area and context.area.type == "VIEW_3D":
            context.space_data.overlay.show_overlays = True
            region = next((r for r in context.area.regions if r.type == "WINDOW"), None)
            if region:
                with context.temp_override(region=region):
                    if bpy.ops.view3d.view_selected.poll():
                        bpy.ops.view3d.view_selected(use_all_regions=False)
        return {"FINISHED"}


class MC_OT_Trial(Operator):
    bl_idname = "modeling_coach.trial"
    bl_label = "別シーンで比較 / Preview in new scene"
    bl_options = {"UNDO"}
    target: StringProperty()

    @classmethod
    def poll(cls, context):
        return RESULT is not None and valid_object(context) and context.window is not None and not JOB

    def execute(self, context):
        obj = context.active_object
        if identity(obj) != RESULT.identity or self.target not in RESULT.review.targets:
            return {"CANCELLED"}
        row = next((r for r in RESULT.advice if r["target"] == self.target), None)
        if preview.is_winding(RESULT.review, RESULT.review.targets[self.target]):
            row = {"target": self.target, "edit": "inspect"}
        if row is None:
            return {"CANCELLED"}
        try:
            scene = preview.comparison(context.scene, snapshot(obj), RESULT.review, row, RESULT.lang)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        context.window.scene = scene
        if context.area and context.area.type == "VIEW_3D":
            preview.show_pair(context.space_data, scene)
        return {"FINISHED"}


ERRORS = {
    "matched": (
        "幅の差を減らせる候補なし。全体の一致は未判定です。",
        "No width trial improves this profile.",
    ),
    "axis": ("この方向の候補なし。選択範囲を広げてください。", "Try a wider selection."),
    "clean": (
        "該当箇所なし。形の相談は「形・比率」を選択。",
        "No repair needed under these checks. Try Form.",
    ),
    "length": ("回答が途中で終了。目的を一つに絞ってください。", "Reply cut short. Try one goal."),
    "timeout": ("時間切れ。CPUとGPUの設定を切り替えて再試行。", "Timed out. Try switching the CPU setting."),
    "offline": (
        "Ollama に接続できないか時間切れです。起動して再試行してください。",
        "Start Ollama or retry after a timeout.",
    ),
    "server": (
        "Ollama の処理に失敗しました。モデルと空きメモリを確認してください。",
        "Check Ollama, the model and available memory.",
    ),
    "format": (
        "回答を検証できませんでした。目的を短くして再試行してください。",
        "Unverified reply. Retry with a shorter goal.",
    ),
    "model": ("Ollama にモデルがありません。", "Missing Ollama model."),
    "launch": ("Python を起動できませんでした。", "Could not start Blender's Python."),
    "stopped": ("待機を中止しました。", "Stopped waiting."),
}


def lines(layout, text, width, icon="NONE"):
    for i, line in enumerate(wrap(text, width=width)):
        layout.label(text=line, icon=icon if i == 0 else "BLANK1")


def focus_button(box, target, ja):
    caption = "ここを選択" if ja else "Select here"
    box.operator(
        "modeling_coach.focus",
        text=f"{caption} · {target.code} ({len(target.vertices)})",
        icon="RESTRICT_SELECT_OFF",
    ).target = target.code


def trial_button(box, target, ja):
    box.operator(
        "modeling_coach.trial", text="別シーンで比較" if ja else "Compare in a new scene", icon="DUPLICATE"
    ).target = target.code


def draw_result(layout, result, width):
    review = result.review
    ja = result.lang == "ja"
    totals = review.summary
    layout.label(text=f"{totals['vertices']} verts · {totals['faces']} faces")
    for text in result.delta:
        lines(layout, text, width, "FILE_REFRESH")
    if result.widths:
        box = layout.box()
        lines(box, "全高に対する幅　現状 / 参考" if ja else "Width / height · Mesh vs ref", width)
        for label, (a, b) in zip(("上", "中", "下") if ja else ROWS, result.widths):
            box.label(text=f"{label}   {a:.1%}  /  {b:.1%}")
    if result.status:
        lines(layout, ERRORS.get(result.status, ERRORS["format"])[not ja], width, "ERROR")
        if result.status == "model":
            lines(layout, "ollama pull " + result.model, width)
    if result.advice:
        layout.label(text="AI · " + result.model, icon="LIGHT")
        if result.reference:
            layout.label(text="参考画像あり" if ja else "Reference included", icon="IMAGE_DATA")
        if result.goal:
            lines(layout, result.goal, width)
        for row in result.advice:
            target = review.targets[row["target"]]
            box = layout.box()
            lines(box, target.evidence, width, "INFO")
            lines(box, row["why"], width, "QUESTION")
            if row["edit"] != "inspect":
                trial_button(box, target, ja)
            focus_button(box, target, ja)
            lines(box, instruction(review, row, result.lang), width, "RIGHTARROW")
            lines(box, row["check"], width, "CHECKMARK")
    findings = [t for t in review.targets.values() if t.kind in GUIDES]
    layout.label(text="実測した箇所" if ja else "Measured areas", icon="MESH_DATA")
    if not findings:
        lines(layout, "この検査条件では該当箇所なし。" if ja else "No matches under these checks.", width)
    for target in findings:
        box = layout.box()
        lines(box, target.evidence, width, "INFO")
        focus_button(box, target, ja)
        if preview.is_winding(review, target):
            trial_button(box, target, ja)
        lines(box, target.action, width, "RIGHTARROW")
        lines(box, target.check, width, "CHECKMARK")


class MC_PT_Review(Panel):
    bl_label = "制作中のモデルを添削 / Review"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Modeling Coach"
    bl_order = 0

    def draw(self, context):
        layout = self.layout
        ja = context.scene.mc_settings.language == "ja"
        width = max(
            10, int(context.region.width / context.preferences.system.ui_scale / (15 if ja else 8)) - 4
        )
        opts = context.window_manager.mc_review
        layout.prop(context.scene.mc_settings, "language", text="Language")
        if context.scene.get("mc_original_scene") and "mc_change" in context.scene:
            preview.draw_pair(layout, context.scene, ja)
            return
        if JOB:
            layout.label(text="AI 添削中…" if ja else "Reviewing…", icon="TIME")
            layout.operator("modeling_coach.cancel_review")
        if not valid_object(context):
            lines(
                layout,
                "メッシュを1つ選択。編集モードでは気になる範囲を選べます。"
                if ja
                else "Select one mesh. In Edit Mode, select an area of interest.",
                width,
            )
            return
        layout.label(text=context.active_object.name, icon="MESH_DATA")
        block = layout.column()
        block.enabled = JOB is None
        block.prop(opts, "mode", text="用途" if ja else "Use")
        block.prop(opts, "scope", text="添削対象" if ja else "Focus")
        block.prop(opts, "goal", text="作りたい形" if ja else "Goal")
        block.prop(opts, "model", text="Ollama")
        if opts.model == VISION:
            block.prop(opts, "with_reference", text="参考画像と比較" if ja else "Compare with reference")
            if opts.with_reference:
                block.template_ID(opts, "reference", open="image.open")
                if opts.scope == "form":
                    block.prop(opts, "measure", text="透過正面図の幅を測る" if ja else "Match alpha profile")
                    if opts.measure:
                        lines(
                            block,
                            "全体の幅を比較します。ローカル正面、背景透過、外周に余白が必要です。"
                            if ja
                            else "Full mesh. Front reference with alpha margins.",
                            width,
                        )
        if opts.scope == "form" and not (opts.model == VISION and opts.with_reference and opts.measure):
            block.prop(opts, "axis", text="変える方向" if ja else "Change")
        block.prop(opts, "cpu", text="CPUで処理（VRAM節約）" if ja else "Use CPU (save VRAM)")
        label = (
            ("形状の数値と三方向の図" if opts.model == VISION else "形状の数値")
            if ja
            else ("metrics and three clay views" if opts.model == VISION else "metrics")
        )
        if opts.model == VISION and opts.with_reference:
            label += "・参考画像" if ja else " and reference"
        lines(
            block,
            (label + "と目的をこのPCの Ollama で解析。")
            if ja
            else ("Local Ollama receives " + label + " and goal."),
            width,
        )
        row = block.row(align=True)
        row.operator("modeling_coach.inspect", text="形状検査" if ja else "Check").operation = "check"
        row.operator("modeling_coach.inspect", text="AI 添削" if ja else "AI review").operation = "ai"
        if RESULT and RESULT.identity == identity(context.active_object):
            draw_result(layout, RESULT, width)


CLASSES = (
    MCReviewOptions,
    MC_OT_Inspect,
    MC_OT_Focus,
    MC_OT_CancelReview,
    MC_OT_Trial,
    preview.MC_OT_Mix,
    preview.MC_OT_Return,
    MC_PT_Review,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.mc_review = PointerProperty(type=MCReviewOptions)
    bpy.app.handlers.load_pre.append(clear)


def unregister():
    clear()
    bpy.app.handlers.load_pre.remove(clear)
    del bpy.types.WindowManager.mc_review
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
