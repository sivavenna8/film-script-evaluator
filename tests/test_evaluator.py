import pytest

from src.evaluator.app import validate_evaluation


def make_valid_evaluation():
    category = {
        "score": 7,
        "strengths": ["Strong example"],
        "weaknesses": ["Minor issue"],
        "analysis": "Detailed analysis."
    }

    return {
        "overall_score": 7,
        "summary": "Example summary.",
        "plot_structure_and_pacing": category.copy(),
        "character_development_and_motivations": category.copy(),
        "dialogue_and_interactions": category.copy(),
        "subplots_and_themes": category.copy(),
        "originality_and_creativity": category.copy(),
        "top_strengths": ["Strength"],
        "priority_improvements": ["Improvement"],
        "recommendation": "Recommendation."
    }


def test_valid_evaluation_passes():
    evaluation = make_valid_evaluation()

    validate_evaluation(evaluation)


def test_missing_required_field_fails():
    evaluation = make_valid_evaluation()

    del evaluation["summary"]

    with pytest.raises(ValueError):
        validate_evaluation(evaluation)


def test_invalid_score_fails():
    evaluation = make_valid_evaluation()

    evaluation["overall_score"] = 11

    with pytest.raises(ValueError):
        validate_evaluation(evaluation)