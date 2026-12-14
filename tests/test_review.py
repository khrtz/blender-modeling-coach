import pytest

from blender_modeling_coach.review import Mesh, ai_evidence, inspect_mesh, instruction
from blender_modeling_coach.review_worker import checked, request_body


def panel(reverse=False):
    front = (0, 1, 2, 3)
    right = (1, 4, 5, 2)
    return Mesh(
        ((-1, 0, 0), (1, 0, 0), (1, 0, 1), (-1, 0, 1), (1, 1, 0), (1, 1, 1)),
        (),
        (front, right[::-1] if reverse else right),
    )


def test_shape_intent_and_targets():
    mesh = panel()
    report = inspect_mesh(mesh)
    assert report.summary["open_edges"] == 6
    assert not report.summary["observations"]
    assert inspect_mesh(mesh, "closed").targets["T1"].count == 6
    flipped = inspect_mesh(panel(True))
    assert flipped.targets["T1"].vertices == (1, 2)
    assert flipped.targets["T1"].kind == "winding"
    assert flipped.fingerprint != report.fingerprint
    moved = Mesh(((0.1, 0, 0), *mesh.points[1:]), (), mesh.faces)
    assert moved.fingerprint() != report.fingerprint
    assert inspect_mesh(mesh, focus=(1, 2)).targets["S"].vertices == (1, 2)
    assert len(ai_evidence(flipped)["targets"]) == 1


def test_connected_groups_and_distinct_checks():
    m = Mesh(
        ((0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 1, 0), (1, 1, 0), (2, 1, 0), (0, 3, 4)),
        (),
        ((0, 1, 2), (1, 0, 3), (1, 0, 5)),
    )
    r = inspect_mesh(m)
    assert {t.kind for t in r.targets.values()} >= {"overlap", "loose", "collapsed"}
    assert r.summary["observations"]["loose"] == 2
    points = ((0, 0, 0), (0.01, 0, 0), (1, 1, 0), (0.5, 1, 0), (0, 0.5, 0))
    ngon = Mesh(points, (), ((0, 1, 2, 3, 4),))
    assert "ngon" not in inspect_mesh(ngon).summary["observations"]
    assert inspect_mesh(ngon, "deform").summary["observations"] == {"ngon": 1, "sliver": 1}
    with pytest.raises(ValueError):
        inspect_mesh(Mesh((), (), ()))


def test_reply_only_uses_existing_targets_and_known_edits():
    review = inspect_mesh(panel())
    targets = ai_evidence(review)["targets"]
    good = {"target": "R1", "edit": "lower", "why": "test", "check": "test"}
    assert "G Z Z -0.03" in instruction(review, good, "en")
    assert len(checked({"advice": [good, good]}, targets)) == 1
    for patch in [{"target": "T77"}, {"edit": "narrow"}, {"edit": "script"}, {"code": "exec"}, {"why": ""}]:
        with pytest.raises(ValueError):
            checked({"advice": [dict(good, **patch)]}, targets)


def test_request_is_local_model_with_minimal_evidence():
    packet = {
        "model": "qwen3:8b",
        "review": ai_evidence(inspect_mesh(panel(True))),
        "goal": "肩の丸み",
        "language": "ja",
    }
    body = request_body(packet)
    assert body["format"]["properties"]["advice"]["items"]["properties"]["target"]["enum"] == ["T1"]
    assert "images" not in body["messages"][1]
    assert "points" not in packet["review"]
    with pytest.raises(ValueError):
        request_body(dict(packet, model="remote:cloud"))


def test_selection_and_full_row_targets_are_actionable():
    r = inspect_mesh(panel())
    assert set(r.targets["R_TOP"].vertices) == {2, 3, 5}
    assert "S X X 0.97" in instruction(r, {"target": "R_TOP", "edit": "narrow"}, "ja")
    r = inspect_mesh(panel(), focus=[2, 3])
    assert [t["id"] for t in ai_evidence(r)["targets"]] == ["S"]
    assert "deepen" not in r.targets["S"].allowed_edits
