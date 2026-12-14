"""Run in Blender with --factory-startup. Pass -- --live qwen3:8b for real local inference."""

import sys
import time
from pathlib import Path

import bmesh
import bpy

args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
src = args[args.index("--src") + 1] if "--src" in args else Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(src))

from blender_modeling_coach import register, review_ui, unregister  # noqa: E402
from blender_modeling_coach.review import instruction  # noqa: E402


def wait_for_worker():
    while review_ui.JOB:
        time.sleep(0.25)
        review_ui.poll_job()
    result = review_ui.RESULT
    assert result.advice and not result.status, result.status
    for row in result.advice:
        print(
            row["target"], row["why"], instruction(result.review, row, result.lang), row["check"], flush=True
        )
    return result.advice[0]["target"]


def main():
    register()
    obj = bpy.context.active_object
    assert obj.type == "MESH"
    obj.data.polygons[0].flip()
    obj.data.update()
    opts = bpy.context.window_manager.mc_review
    opts.mode = "closed"
    opts.goal = "肩当ての面の陰影が不自然です。面の表裏を確認したい。"
    ops = bpy.ops.modeling_coach
    before = review_ui.snapshot(obj)
    from blender_modeling_coach.review import ai_evidence, inspect_mesh
    from blender_modeling_coach.review_worker import VISION, request_body

    obj.data.calc_loop_triangles()
    packet = {
        "model": VISION,
        "review": ai_evidence(inspect_mesh(before)),
        "goal": "test",
        "language": "en",
        "projection": {
            "points": before.points,
            "triangles": [tuple(t.vertices) for t in obj.data.loop_triangles],
            "highlight": [0, 1, 2, 3],
        },
    }
    data = request_body(packet)
    assert data["messages"][1]["images"][0].startswith("iVBOR")
    assert "projection" not in data["messages"][1]["content"]
    assert ops.inspect() == {"FINISHED"}
    target = review_ui.RESULT.review.targets["T1"]
    assert target.kind == "winding" and target.count == 4
    if "--live" in args:
        opts.model = args[args.index("--live") + 1]
        assert ops.inspect(operation="ai") == {"FINISHED"}
        assert wait_for_worker() == "T1"
    source = bpy.context.scene
    area = next(a for a in bpy.context.window.screen.areas if a.type == "VIEW_3D")
    with bpy.context.temp_override(area=area):
        assert ops.trial(target="T1") == {"FINISHED"}
        pair = bpy.context.scene
        assert pair != source and "4 → 0" in pair["mc_change"]
        assert all(o.data != obj.data for o in pair.objects)
        assert ops.return_to_source() == {"FINISHED"} and bpy.context.scene == source
    assert review_ui.snapshot(obj) == before
    assert ops.focus(target="T1") == {"FINISHED"}
    bm = bmesh.from_edit_mesh(obj.data)
    assert {v.index for v in bm.verts if v.select} == set(target.vertices)
    assert review_ui.snapshot(obj).points == before.points
    assert ops.inspect() == {"FINISHED"} and "S" in review_ui.RESULT.review.targets
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    assert ops.focus(target="T1") == {"CANCELLED"}
    assert ops.inspect() == {"FINISHED"}
    assert not review_ui.RESULT.review.summary["observations"]
    assert review_ui.RESULT.delta and "4 → 0" in review_ui.RESULT.delta[0]
    print("Recheck", review_ui.RESULT.delta, flush=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    opts.mode = "general"
    opts.scope = "form"
    opts.axis = "width"
    opts.goal = "小さなリュックの上部を軽くすぼめたい。どの範囲を変える？"
    if "--live" in args:
        assert ops.inspect(operation="ai") == {"FINISHED"}
        code = wait_for_worker()
        assert code.startswith("R")
        assert review_ui.RESULT.advice[0]["edit"] in ("narrow", "widen")
        assert ops.focus(target=code) == {"FINISHED"}
        bpy.ops.object.mode_set(mode="OBJECT")
    assert ops.inspect() == {"FINISHED"}
    result = review_ui.RESULT
    result.advice = [{"target": "R_TOP", "edit": "narrow", "why": "trial", "check": "trial"}]
    original = review_ui.snapshot(obj)
    assert ops.focus(target="R_TOP") == {"FINISHED"}
    assert ops.trial(target="R_TOP") == {"FINISHED"}
    b = bpy.context.active_object
    key = b.data.shape_keys.key_blocks["Proposal"]
    ids = result.review.targets["R_TOP"].vertices
    assert all(abs(abs(key.data[i].co.x) - 0.97) < 1e-5 for i in ids)
    assert ops.mix(amount=0) == {"FINISHED"} and key.value == 0
    assert ops.mix(amount=1) == {"FINISHED"} and key.value == 1
    assert ops.return_to_source() == {"FINISHED"}
    assert bpy.context.scene == source and review_ui.snapshot(obj) == original
    if obj.mode == "EDIT":
        bpy.ops.object.mode_set(mode="OBJECT")
    obj.data.vertices[0].co.x += 0.125
    assert ops.trial(target="R_TOP") == {"CANCELLED"}
    assert ops.focus(target="R1") == {"CANCELLED"}
    assert obj.mode == "OBJECT"
    unregister()
    print("Review checks passed")


main()
