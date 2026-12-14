"""Open review-practice.blend and check measured width matching, workers and trial isolation."""

import sys
import time
from pathlib import Path

import bpy

args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
src = args[args.index("--src") + 1] if "--src" in args else Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(src))

from blender_modeling_coach import register, review_ui, unregister  # noqa: E402
from blender_modeling_coach.review_worker import VISION, request_body  # noqa: E402


def test_reference():
    register()
    opts = bpy.context.window_manager.mc_review
    opts.scope = "form"
    opts.model = VISION
    opts.goal = "参考の瓶に胴体の幅を近づけたい。どの面を変える？"
    opts.reference = bpy.data.images["Coach · Bottle"]
    opts.with_reference = opts.measure = True
    obj = bpy.context.active_object
    mesh = review_ui.snapshot(obj)
    ops = bpy.ops.modeling_coach
    packets = []
    start = review_ui.start
    review_ui.start = packets.append
    try:
        assert ops.inspect(operation="ai") == {"FINISHED"}
    finally:
        review_ui.start = start
    result = review_ui.RESULT
    print("Width / height", result.widths, flush=True)
    assert packets and len(request_body(packets[0])["messages"][1]["images"]) == 2
    assert result.targets[0]["id"] == "R_MID"
    assert result.targets[0]["allowed_edits"] == ["widen"]
    if "--live" in args:
        start(packets[0])
        while review_ui.JOB:
            time.sleep(0.2)
            review_ui.poll_job()
        print(result.advice, result.status, flush=True)
        assert result.advice and result.advice[0]["target"] == "R_MID"
        assert result.advice[0]["edit"] == "widen"
    else:
        result.advice = [{"target": "R_MID", "edit": "widen", "why": "test", "check": "test"}]
    assert ops.trial(target="R_MID") == {"FINISHED"}
    print("Trial", bpy.context.scene["mc_change"], flush=True)
    assert ops.return_to_source() == {"FINISHED"}
    assert review_ui.snapshot(obj) == mesh
    unregister()
    print("Reference check passed")


test_reference()
