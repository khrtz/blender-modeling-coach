import numpy as np
import pytest

from blender_modeling_coach import Mesh, inspect_mesh
from blender_modeling_coach.plans import trial
from blender_modeling_coach.projection import project, thumbnail
from blender_modeling_coach.review import ai_evidence
from blender_modeling_coach.silhouette import alpha_profile, match_front


def box():
    points = tuple((x, 0, z) for z in [0, 1, 2, 3] for x in (-1, 1))
    return Mesh(points, (), ((0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)))


def test_form_can_be_reviewed_even_with_open_edges():
    review = inspect_mesh(box(), "closed")
    assert ai_evidence(review, "repair")["targets"][0]["kind"] == "boundary"
    shapes = ai_evidence(review, "form", "width")["targets"]
    assert shapes and all(t["allowed_edits"] == ["narrow", "widen"] for t in shapes)
    assert not ai_evidence(inspect_mesh(box()), "repair")["targets"]


def test_match_is_height_normalized_and_excludes_non_improving_plans():
    p = np.zeros((100, 100, 4))
    p[5:95, 20:80, 3] = 1
    p[65:95, 10:90, 3] = 1
    profile = alpha_profile(p, 100, 100)
    assert profile == pytest.approx([80 / 90, 60 / 90, 60 / 90])
    mesh = box()
    review = inspect_mesh(mesh)
    current, choices = match_front(mesh, review, profile)
    assert current == pytest.approx([2 / 3] * 3)
    assert len(choices) == 1 and choices[0].region == "R_TOP"
    assert choices[0].edit == "widen" and choices[0].improvement > 0
    assert not match_front(mesh, review, current)[1]
    assert thumbnail(p, 100, 100).startswith(b"\x89PNG")
    with pytest.raises(ValueError):
        alpha_profile(np.ones_like(p), 100, 100)


def test_trial_uses_only_allowed_vertices_and_edit():
    mesh = box()
    review = inspect_mesh(mesh, focus=[6, 7])
    result = trial(mesh, review, {"target": "S", "edit": "narrow"})
    assert result.points[:6] == mesh.points[:6]
    assert result.points[6][0] == -0.97 and mesh.points[6][0] == -1
    with pytest.raises(ValueError):
        trial(mesh, review, {"target": "S", "edit": "deepen"})
    with pytest.raises(ValueError):
        trial(Mesh(mesh.points, (), mesh.faces[::-1]), review, {"target": "S", "edit": "widen"})


def test_single_selected_point_is_visible():
    points = box().points
    triangles = [(0, 1, 3), (3, 2, 0)]
    assert project(points, triangles) != project(points, triangles, highlight=[1])
