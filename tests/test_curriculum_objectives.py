"""Curriculum agent: a learning objective for every module.

Normal, negative (weak context, wrong LLM output, failures) and boundary cases.
All LLM replies are mocked; no live Hugging Face or Gemini calls are made.
"""
import pytest

from backend.app.models.schemas import LearningPlan

EXISTING_FIELDS = {"topic", "score", "priority", "recommended_difficulty", "recommended_action", "study_material"}


def by_topic(plan):
    return {module["topic"]: module for module in plan["learning_path"]}


# --------------------------------------------------------------- normal cases

def test_rules_only_every_module_gets_objective_from_notes(planner, report, notes):
    plan = planner.create_learning_path(report, {"topic_materials": notes}, course_title="Python Programming")
    modules = by_topic(plan)

    for topic, module in modules.items():
        assert EXISTING_FIELDS <= module.keys(), "existing fields must stay"
        assert module["objective_source"] == "course_notes"
        assert module["learning_objective"].startswith("Explain in your own words: ")
        # The quoted sentence comes word for word from that topic's own notes.
        quoted = module["learning_objective"].removeprefix("Explain in your own words: ")
        assert quoted in " ".join(notes[topic])

    assert modules["Loops"]["learning_objective"].endswith("Loops execute a block of code repeatedly.")
    assert plan["generated_by"] == "rules" and plan["llm_model"] is None


def test_existing_behaviour_unchanged(planner, report, notes):
    plan = planner.create_learning_path(report, {"topic_materials": notes})
    path = plan["learning_path"]

    assert [m["topic"] for m in path] == ["Loops", "Functions", "Variables"], "weakest first"
    assert [m["priority"] for m in path] == ["High", "Medium", "Low"]
    assert [m["recommended_difficulty"] for m in path] == ["easy", "medium", "hard"]
    assert path[0]["study_material"] == notes["Loops"]
    assert plan["coach_summary"] is None
    assert plan["message"]
    LearningPlan.model_validate(plan)


def test_llm_objective_used_when_grounded(planner, fake_llm, report, notes):
    sent = fake_llm({
        "summary": "Focus on loops first.",
        "topics": [
            {"topic": "Loops", "action": "Trace three for loops by hand.",
             "objective": "Use a for loop with range to iterate over items in an iterable."},
            {"topic": "functions", "action": "Write two small functions.",
             "objective": "Define a function with the def keyword that can take parameters and return a value."},
        ],
    })
    plan = planner.create_learning_path(report, {"topic_materials": notes}, course_title="Python Programming")
    modules = by_topic(plan)

    assert len(sent) == 1, "one LLM request per plan"
    assert "objective" in sent[0]["system"] and "Never invent facts" in sent[0]["system"]
    assert modules["Loops"]["objective_source"] == "llm"
    assert modules["Loops"]["learning_objective"].startswith("Use a for loop")
    assert modules["Functions"]["objective_source"] == "llm", "topic match is case-insensitive"
    # A topic the LLM skipped keeps its rule-based objective.
    assert modules["Variables"]["objective_source"] == "course_notes"
    assert modules["Loops"]["recommended_action"] == "Trace three for loops by hand."
    assert plan["generated_by"] == "llm" and plan["coach_summary"] == "Focus on loops first."


# ---------------------------------------------------- weak or missing context

@pytest.mark.parametrize("material", [None, [], [""], ["   "], ["Loops repeat code."]])
def test_weak_or_missing_notes_mark_objective_unavailable(planner, report, notes, material):
    notes["Loops"] = material
    plan = planner.create_learning_path(report, {"topic_materials": notes})
    loops = by_topic(plan)["Loops"]

    assert loops["learning_objective"] is None
    assert loops["objective_source"] == "unavailable"
    assert by_topic(plan)["Functions"]["objective_source"] == "course_notes", "other modules unaffected"


@pytest.mark.parametrize("context", [None, {}, {"topic_materials": None}, {"topic_materials": {}}])
def test_no_retrieved_context_at_all(planner, report, context):
    plan = planner.create_learning_path(report, context)
    assert all(m["objective_source"] == "unavailable" for m in plan["learning_path"])
    assert len(plan["learning_path"]) == 3


def test_llm_cannot_add_objective_where_notes_are_weak(planner, fake_llm, report, notes):
    notes["Loops"] = []
    sent = fake_llm({"topics": [{"topic": "Loops", "action": "Practise.",
                                 "objective": "Explain how loops work in Python with range and iterables."}]})
    plan = planner.create_learning_path(report, {"topic_materials": notes})

    assert "Loops: score 0%, priority High; notes: none" in sent[0]["user"]
    assert by_topic(plan)["Loops"]["objective_source"] == "unavailable"
    assert by_topic(plan)["Loops"]["learning_objective"] is None


# ------------------------------------------------------- wrong LLM output

@pytest.mark.parametrize("reply", [
    None,
    "not json",
    ["a", "list"],
    {"topics": 5},
    {"topics": ["Loops"]},
    {"topics": [{"topic": 3, "objective": "Use a for loop with range to iterate over items."}]},
    {"topics": [{"topic": "Loops", "objective": 42}]},
    {"topics": [{"topic": "Loops", "objective": ["Use a for loop"]}]},
    {"topics": [{"topic": "Loops", "objective": ""}]},
])
def test_malformed_llm_output_keeps_rule_objectives(planner, fake_llm, report, notes, reply):
    fake_llm(reply)
    plan = planner.create_learning_path(report, {"topic_materials": notes})

    assert all(m["objective_source"] == "course_notes" for m in plan["learning_path"])
    LearningPlan.model_validate(plan)


def test_invented_objective_is_rejected(planner, fake_llm, report, notes):
    fake_llm({"topics": [{"topic": "Loops", "action": "Practise.",
                          "objective": "Master quantum entanglement algorithms using Kubernetes clusters."}]})
    loops = by_topic(planner.create_learning_path(report, {"topic_materials": notes}))["Loops"]

    assert loops["objective_source"] == "course_notes"
    assert "quantum" not in loops["learning_objective"]
    assert loops["recommended_action"] == "Practise.", "valid parts of the reply are still used"


# ---------------------------------------------------------------- failures

@pytest.mark.parametrize("error", [RuntimeError("boom"), TimeoutError(), ValueError("bad")])
def test_llm_exception_falls_back_to_rules(planner, fake_llm, report, notes, error):
    fake_llm(error)
    plan = planner.create_learning_path(report, {"topic_materials": notes})

    assert plan["generated_by"] == "rules"
    assert all(m["objective_source"] == "course_notes" for m in plan["learning_path"])


# ---------------------------------------------------------- boundary cases

def test_empty_performance_report(planner):
    plan = planner.create_learning_path({"topic_performance": [], "weak_topics": [], "strong_topics": []})
    assert plan["learning_path"] == [] and plan["generated_by"] == "rules"


def test_context_word_threshold(planner):
    sentence = "Loops execute a block of code repeatedly in every program."  # 10 words
    just_enough = [sentence + " " + " ".join(["word"] * (planner.MIN_CONTEXT_WORDS - 10))]
    one_short = [sentence + " " + " ".join(["word"] * (planner.MIN_CONTEXT_WORDS - 11))]

    assert planner.has_strong_context(just_enough)
    assert planner.rule_based_objective(just_enough) == f"Explain in your own words: {sentence}"
    assert not planner.has_strong_context(one_short)
    assert planner.rule_based_objective(one_short) is None


def test_objective_length_limits(planner, notes):
    material = notes["Loops"]

    def objective_of_length(n):
        text = "Use a for loop with range over items in an iterable"
        while len(text) < n:
            text += " loop"
        return text[:n]

    assert planner.is_grounded_objective(objective_of_length(planner.OBJECTIVE_MAX_CHARS), material)
    assert not planner.is_grounded_objective(objective_of_length(planner.OBJECTIVE_MAX_CHARS + 1), material)
    assert len("Loops use range") == planner.OBJECTIVE_MIN_CHARS
    assert planner.is_grounded_objective("Loops use range", material)
    assert not planner.is_grounded_objective("Loops, range.", material), "shorter than the minimum"


def test_notes_without_a_usable_sentence(planner):
    code_only = ["count = 0 while count < 5: print(count) count += 1 " * 4]
    assert planner.has_strong_context(code_only)
    assert planner.rule_based_objective(code_only) is None
    assert planner.apply_rule_objective({"topic": "Loops", "study_material": code_only})["objective_source"] == "unavailable"


def test_rule_prefers_sentence_that_names_the_topic(planner):
    material = ["Conditions are combined with AND, OR and NOT in many queries today. "
                "The WHERE clause filters rows before they are grouped or returned to the caller. "
                "Comparison operators include equals and less than."]
    assert planner.rule_based_objective(material, "Filtering").endswith("The WHERE clause filters rows before they are grouped or returned to the caller.")
    assert planner.rule_based_objective(material).endswith("Conditions are combined with AND, OR and NOT in many queries today.")


def test_single_topic_plan(planner, notes):
    report = {"topic_performance": [{"topic": "Loops", "score": 40}], "weak_topics": ["Loops"], "strong_topics": []}
    plan = planner.create_learning_path(report, {"topic_materials": notes})
    assert len(plan["learning_path"]) == 1
    assert plan["learning_path"][0]["objective_source"] == "course_notes"
