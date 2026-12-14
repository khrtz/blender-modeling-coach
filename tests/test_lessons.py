import pytest

from blender_modeling_coach import LESSONS, inspect_faces
from blender_modeling_coach.lessons import PRACTICE, lesson_text


def test_both_languages_provide_reasons_actions_topology_and_checks():
    assert set(LESSONS) == {"hair", "armor", "mouth", "face", "band", "metal", "outline", "print"}
    for choice in LESSONS.values():
        for locale in ("ja", "en"):
            lesson = choice[locale]
            assert len(lesson.steps) == 3
            notes = lesson_text(lesson)
            assert lesson.topology in notes and lesson.choices in notes and lesson.intent in notes
            assert all(
                step.tool in notes and step.reason in notes and step.check in notes for step in lesson.steps
            )
            assert all(len(actions) == 2 for actions in PRACTICE[lesson.title])
            assert all(action in notes for actions in PRACTICE[lesson.title] for action in actions)


def test_faces_counts_boundaries_and_overconnected_edges_without_grading():
    assert inspect_faces([(0, 1, 2, 3), (1, 4, 5, 2)]).boundary_edges == 6
    inspection = inspect_faces([(0, 1, 2), (1, 0, 3), (0, 1, 4)])
    assert inspection.edges_with_more_than_two_faces == 1 and inspection.quads == 0
    with pytest.raises(ValueError, match="unique"):
        inspect_faces([(0, 1, 1)])


def test_study_prompts_controls_and_sources():
    from blender_modeling_coach import CONTROLS, REFERENCES, SOURCES

    assert set(CONTROLS) == set(REFERENCES) == set(LESSONS) - {"hair", "armor", "mouth"}
    for key, controls in CONTROLS.items():
        assert len(REFERENCES[key]) >= 2
        for lang in ("ja", "en"):
            notes = lesson_text(LESSONS[key][lang])
            for name, ja, en in REFERENCES[key]:
                assert (ja if lang == "ja" else en) in notes
                assert SOURCES[name].startswith("https://") and SOURCES[name] in notes
            for control in controls:
                assert control.name in notes
                assert min(control.low, control.high) < control.default < max(control.low, control.high)
