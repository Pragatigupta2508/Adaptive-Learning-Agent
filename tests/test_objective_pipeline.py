"""Objectives across the rest of the system: schema compatibility, the LangGraph
workflow, the adaptive engine, secret handling and the no-network guarantee."""
import logging

import pytest
from pydantic import ValidationError

from backend.app.models.schemas import LearningModule, LearningPlan

LEGACY_MODULE = {
    "topic": "Loops", "score": 20, "priority": "High", "recommended_difficulty": "easy",
    "recommended_action": "Revise loops.", "study_material": [],
}


# ------------------------------------------------------------------ schemas

def test_legacy_plan_without_objectives_still_validates():
    plan = LearningPlan.model_validate({"learning_path": [LEGACY_MODULE], "message": "old plan"})
    module = plan.learning_path[0]
    assert module.learning_objective is None and module.objective_source is None


def test_schema_keeps_extra_fields():
    module = LearningModule.model_validate({**LEGACY_MODULE, "custom_note": "kept"})
    assert module.model_dump()["custom_note"] == "kept"


@pytest.mark.parametrize("bad", [
    {"objective_source": "guess"},
    {"priority": "Urgent"},
    {"recommended_difficulty": "extreme"},
    {"topic": ""},
])
def test_schema_rejects_invalid_values(bad):
    with pytest.raises(ValidationError):
        LearningModule.model_validate({**LEGACY_MODULE, **bad})


# ------------------------------------------------------------ workflow (graph)

def test_workflow_attaches_objectives_and_still_builds_assignment(monkeypatch, planner, notes):
    from backend.app.agents import learning_workflow
    from backend.app.agents.assignment_generator import build_diagnostic

    def fake_retrieve(query, topic=None, course_id=None, n_results=3):
        return {"documents": [notes.get(topic, [])]}

    monkeypatch.setattr(learning_workflow, "retrieve_context", fake_retrieve)

    questions = build_diagnostic("python")
    answers = [{"question_id": q["question_id"], "topic": q["topic"], "difficulty": q.get("difficulty", "easy"),
                "answer": q["correct_answer"] if i % 2 else "wrong", "correct_answer": q["correct_answer"]}
               for i, q in enumerate(questions)]

    state = learning_workflow.learning_workflow.invoke({"course_id": "python", "answers": answers})
    path = state["learning_plan"]["learning_path"]

    assert path and all("objective_source" in m for m in path)
    for module in path:
        if module["topic"] in notes:
            assert module["objective_source"] == "course_notes"
        else:
            assert module["objective_source"] == "unavailable", "topics with no notes are not invented"
    assert state["assignment"]["questions"], "assignment generation still works"
    LearningPlan.model_validate(state["learning_plan"])


def test_retrieval_failure_gives_unavailable_objectives(monkeypatch, planner):
    from backend.app.agents import learning_workflow

    def broken(*args, **kwargs):
        raise RuntimeError("vector store down")

    monkeypatch.setattr(learning_workflow, "retrieve_context", broken)
    report = {"topic_performance": [{"topic": "Loops", "score": 0}], "weak_topics": ["Loops"], "strong_topics": []}

    context = learning_workflow.knowledge_retrieval_node({"course_id": "python", "performance_report": report})
    plan = learning_workflow.curriculum_planner_node({"course_id": "python", "performance_report": report, **context})

    assert plan["learning_plan"]["learning_path"][0]["objective_source"] == "unavailable"


# ---------------------------------------------------------- adaptive engine

def evaluation(scores):
    return {"topic_feedback": [{"topic": t, "score": s} for t, s in scores.items()], "results": []}


def test_adaptation_keeps_objectives(planner, report, notes):
    from backend.app.agents.adaptive_engine import adapt_learning_path

    previous = planner.create_learning_path(report, {"topic_materials": notes})["learning_path"]
    adapted = adapt_learning_path(evaluation({"Loops": 100, "Functions": 0}), previous)["updated_learning_path"]
    modules = {m["topic"]: m for m in adapted}
    before = {m["topic"]: m for m in previous}

    for topic in ("Loops", "Functions"):
        assert modules[topic]["learning_objective"] == before[topic]["learning_objective"]
        assert modules[topic]["objective_source"] == before[topic]["objective_source"]
    assert [m["topic"] for m in adapted] == ["Functions", "Loops"], "weakest first"


def test_adaptation_backfills_legacy_plans(planner, notes):
    from backend.app.agents.adaptive_engine import adapt_learning_path

    legacy = [{**LEGACY_MODULE, "study_material": notes["Loops"]}, {**LEGACY_MODULE, "topic": "Functions"}]
    adapted = {m["topic"]: m for m in adapt_learning_path(evaluation({"Loops": 30, "Functions": 30}), legacy)["updated_learning_path"]}

    assert adapted["Loops"]["objective_source"] == "course_notes"
    assert adapted["Functions"]["objective_source"] == "unavailable"


def test_adaptation_without_previous_plan(planner):
    from backend.app.agents.adaptive_engine import adapt_learning_path

    adapted = adapt_learning_path(evaluation({"Loops": 50}), None)["updated_learning_path"]
    assert adapted[0]["objective_source"] == "unavailable"


def test_adaptation_does_not_ask_llm_for_new_objectives(planner, fake_llm, report, notes):
    from backend.app.agents.adaptive_engine import adapt_learning_path

    previous = planner.create_learning_path(report, {"topic_materials": notes})["learning_path"]
    sent = fake_llm({"topics": [{"topic": "Loops", "action": "Keep going.",
                                 "objective": "Use a for loop with range over items in an iterable."}]})
    adapted = adapt_learning_path(evaluation({"Loops": 60}), previous)["updated_learning_path"]

    assert "objective" not in sent[0]["system"]
    assert adapted[0]["objective_source"] == "course_notes", "objectives stay stable after practice"
    assert adapted[0]["recommended_action"] == "Keep going."


# ------------------------------------------------------- secrets and network

def test_llm_failure_never_leaks_the_api_key(monkeypatch, caplog):
    import requests
    from backend.app.services import knowledge_base as kb

    secret = "test-key-must-not-leak-123"
    monkeypatch.setattr(kb.settings, "LLM_API_KEY", secret)
    monkeypatch.setattr(kb.settings, "LLM_MIN_SECONDS_BETWEEN_REQUESTS", 0)
    monkeypatch.setattr(kb, "get_llm_mode", lambda: "llm")
    monkeypatch.setattr(kb, "_reserve_daily_request", lambda: True)
    kb._llm_cache.clear()

    def failing_post(url, headers=None, **kwargs):
        assert headers["Authorization"] == f"Bearer {secret}"
        raise requests.ConnectionError("connection refused")

    monkeypatch.setattr(kb.requests, "post", failing_post)
    with caplog.at_level(logging.WARNING):
        assert kb.generate_json("system", "user") is None

    assert secret not in caplog.text
    assert "rule-based" in caplog.text


def test_coach_failure_log_hides_error_details(planner, fake_llm, report, notes, caplog):
    fake_llm(RuntimeError("Bearer secret-token-xyz rejected"))
    with caplog.at_level(logging.WARNING):
        planner.create_learning_path(report, {"topic_materials": notes})
    assert "secret-token-xyz" not in caplog.text


def test_no_hugging_face_model_is_downloaded():
    import sys
    from backend.app.services import knowledge_base as kb

    stub = sys.modules["sentence_transformers"].SentenceTransformer
    assert stub.__name__ == "FakeSentenceTransformer"
    assert isinstance(kb.get_embedding_model(), stub)


def test_knowledge_base_failure_does_not_break_planning(monkeypatch, planner, report):
    """If the vector store or model cannot load, retrieval fails fast and plans fall back to rules."""
    from backend.app.agents import learning_workflow
    from backend.app.services import knowledge_base as kb

    def broken_model(name):
        raise OSError("model download failed")

    monkeypatch.setattr(kb, "SentenceTransformer", broken_model)
    monkeypatch.setitem(kb._store, "model", None)
    monkeypatch.setitem(kb._store, "failed_at", None)

    with pytest.raises(OSError):
        kb.retrieve_context("loops", topic="Loops", course_id="python")
    with pytest.raises(RuntimeError):  # second call fails fast instead of retrying the download
        kb.retrieve_context("loops", topic="Loops", course_id="python")

    context = learning_workflow.knowledge_retrieval_node({"course_id": "python", "performance_report": report})
    plan = learning_workflow.curriculum_planner_node({"course_id": "python", "performance_report": report, **context})
    assert all(m["objective_source"] == "unavailable" for m in plan["learning_plan"]["learning_path"])


def test_invalid_plan_is_returned_not_raised(planner, notes):
    report = {"topic_performance": [{"topic": "Loops", "score": "n/a"}], "weak_topics": ["Loops"], "strong_topics": []}
    plan = planner.create_learning_path(report, {"topic_materials": notes})
    assert plan["learning_path"][0]["topic"] == "Loops"
