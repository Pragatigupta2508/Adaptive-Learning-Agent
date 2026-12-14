import logging
import re

from pydantic import ValidationError

from backend.app.core.config import settings
from backend.app.models.schemas import LearningPlan
from backend.app.services.knowledge_base import generate_json, llm_enabled

PRIORITY_TO_DIFFICULTY = {
    "High": "easy",
    "Medium": "medium",
    "Low": "hard"
}


logger = logging.getLogger(__name__)

PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}

# ---------------------------------------------------------------------------
# Learning objectives
#
# Every module gets a learning objective taken only from our own course notes
# (the retrieved knowledge-base chunks). Nothing is invented:
#   - enough notes  -> LLM objective, accepted only if it is grounded in the notes,
#                      otherwise a rule-based objective quoting the notes
#   - weak/no notes -> no objective, marked "unavailable"
# ---------------------------------------------------------------------------

MIN_CONTEXT_WORDS = 25          # fewer words of notes than this counts as weak context
OBJECTIVE_MIN_CHARS = 15
OBJECTIVE_MAX_CHARS = 220
GROUNDING_MIN_RATIO = 0.6       # share of an LLM objective's key words that must appear in the notes
RULE_SENTENCE_WORDS = (5, 30)   # length of a notes sentence usable as an objective

OBJECTIVE_UNAVAILABLE_MESSAGE = "Not enough course material for this topic to state an objective."

# Words that carry no subject content, so they are ignored by the grounding check.
_NEUTRAL_WORDS = {
    "able", "apply", "applying", "build", "compare", "correctly", "define", "demonstrate",
    "describe", "difference", "differences", "explain", "examples", "identify", "learner",
    "learners", "module", "own", "recognise", "recognize", "should", "student", "students",
    "their", "them", "these", "this", "those", "understand", "understanding", "using",
    "when", "where", "which", "will", "with", "within", "without", "words", "write", "your",
    "between", "about", "from", "into", "that", "they", "what", "how", "why", "each",
}


def context_words(material):
    return " ".join(chunk for chunk in (material or []) if isinstance(chunk, str)).split()


def has_strong_context(material):
    return len(context_words(material)) >= MIN_CONTEXT_WORDS


def _sentences(material):
    text = " ".join(context_words(material))
    return re.split(r"(?<=[.!?])\s+", text)


def _mentions_topic(sentence, topic):
    """True if the sentence names the topic (matched on word stems, e.g. "filtering" ~ "filters")."""
    stems = [word[:5] for word in re.findall(r"[a-z]{3,}", (topic or "").lower()) if word != "and"]
    text = sentence.lower()
    return any(stem in text for stem in stems)


def rule_based_objective(material, topic=None):
    """Objective quoting a usable sentence of the course notes, or None.

    Sentences that name the topic are preferred; otherwise the first usable one.
    """
    if not has_strong_context(material):
        return None

    low, high = RULE_SENTENCE_WORDS
    usable = [
        sentence for sentence in _sentences(material)
        if (low <= len(sentence.split()) <= high and sentence[:1].isupper() and sentence.endswith(".")
            and "=" not in sentence and not sentence.rstrip(".").endswith(":")
            and len(f"Explain in your own words: {sentence}") <= OBJECTIVE_MAX_CHARS)
    ]
    if not usable:
        return None
    preferred = [sentence for sentence in usable if _mentions_topic(sentence, topic)] if topic else []
    return f"Explain in your own words: {(preferred or usable)[0]}"


def apply_rule_objective(item):
    """Return the module with a rule-based objective (or the unavailable marker)."""
    objective = rule_based_objective(item.get("study_material"), item.get("topic"))
    return {
        **item,
        "learning_objective": objective,
        "objective_source": "course_notes" if objective else "unavailable",
    }


def _key_words(text):
    return {word for word in re.findall(r"[a-z][a-z0-9_]{3,}", text.lower()) if word not in _NEUTRAL_WORDS}


def is_grounded_objective(objective, material):
    """Accept an LLM objective only if it is a sensible length and built from the notes."""
    if not isinstance(objective, str):
        return False
    objective = objective.strip()
    if not OBJECTIVE_MIN_CHARS <= len(objective) <= OBJECTIVE_MAX_CHARS:
        return False
    if not has_strong_context(material):
        return False

    words = _key_words(objective)
    if len(words) < 2:
        return False
    notes = set(re.findall(r"[a-z][a-z0-9_]{3,}", " ".join(context_words(material)).lower()))
    return len(words & notes) / len(words) >= GROUNDING_MIN_RATIO


# ---------------------------------------------------------------------------
# LLM coach
# ---------------------------------------------------------------------------

COACH_SYSTEM_PROMPT = (
    "You are the LLM coach inside an adaptive learning app. "
    "Using only the scores and course notes given, write brief, specific, encouraging study advice. "
    "Reply with JSON only, no markdown: "
    '{"summary": "<2 sentences for the student>", '
    '"topics": [{"topic": "<topic name exactly as given>", "action": "<one concrete next step, max 30 words>"}]}'
)

COACH_OBJECTIVES_SYSTEM_PROMPT = (
    "You are the LLM coach inside an adaptive learning app. "
    "Using only the scores and course notes given, write brief, specific, encouraging study advice "
    "and one learning objective per topic. "
    "Each objective starts with a verb, is at most 25 words and uses only facts stated in that topic's notes. "
    'If a topic says "notes: none", set its objective to an empty string. Never invent facts. '
    "Reply with JSON only, no markdown: "
    '{"summary": "<2 sentences for the student>", '
    '"topics": [{"topic": "<topic name exactly as given>", "action": "<one concrete next step, max 30 words>", '
    '"objective": "<learning objective or empty string>"}]}'
)


def coach_learning_path(learning_path, course_title="this course", stage="placement check",
                        mistakes=None, with_objectives=False):
    """LLM coach: personalise the advice for a whole path in ONE request.

    Rewrites each topic's recommended_action, returns a short summary and,
    when with_objectives is set, replaces rule-based objectives with LLM
    objectives that pass the grounding check. Priorities, difficulty and
    scores stay rule-based. Returns (path, summary, source).
    Any problem with the LLM returns the path unchanged.
    """
    if not learning_path or not llm_enabled():
        return learning_path, None, "rules"

    try:
        return _coach(learning_path, course_title, stage, mistakes, with_objectives)
    except Exception as error:
        logger.warning("LLM coach failed (%s); using rule-based advice.", type(error).__name__)
        return learning_path, None, "rules"


def _coach(learning_path, course_title, stage, mistakes, with_objectives=False):
    lines = []
    for item in learning_path:
        notes = " ".join((item.get("study_material") or [])[:1])[:350]
        if with_objectives and not has_strong_context(item.get("study_material")):
            notes = "none"
        lines.append(
            f"- {item['topic']}: score {item.get('score', 0)}%, priority {item.get('priority')}"
            + (f"; notes: {notes}" if notes else "")
        )

    prompt = f"Course: {course_title}\nStage: after the student's {stage}\nTopics:\n" + "\n".join(lines)
    if mistakes:
        prompt += "\nQuestions answered wrongly:\n" + "\n".join(f"- {m}" for m in mistakes[:5])

    system_prompt = COACH_OBJECTIVES_SYSTEM_PROMPT if with_objectives else COACH_SYSTEM_PROMPT
    result = generate_json(system_prompt, prompt)
    if not isinstance(result, dict):
        return learning_path, None, "rules"

    topics = result.get("topics")
    actions, objectives = {}, {}
    for entry in topics if isinstance(topics, list) else []:
        if not (isinstance(entry, dict) and isinstance(entry.get("topic"), str)):
            continue
        name = entry["topic"].strip().lower()
        if isinstance(entry.get("action"), str) and entry["action"].strip():
            actions[name] = entry["action"].strip()[:300]
        if with_objectives and isinstance(entry.get("objective"), str):
            objectives[name] = entry["objective"].strip()

    coached = []
    used_objective = False
    for item in learning_path:
        name = item["topic"].lower()
        updated = {**item}
        if name in actions:
            updated["recommended_action"] = actions[name]
        objective = objectives.get(name)
        if objective and is_grounded_objective(objective, item.get("study_material")):
            updated["learning_objective"] = objective
            updated["objective_source"] = "llm"
            used_objective = True
        coached.append(updated)

    summary = result.get("summary")
    summary = summary.strip()[:500] if isinstance(summary, str) and summary.strip() else None
    source = "llm" if (actions or summary or used_objective) else "rules"
    return coached, summary, source


# ---------------------------------------------------------------------------
# Curriculum planner agent
# ---------------------------------------------------------------------------

def create_learning_path(performance_report, retrieved_context=None, course_title="this course"):
    """Curriculum planner agent: turn a performance report into an ordered study plan."""
    weak_topics = performance_report.get("weak_topics", [])
    strong_topics = performance_report.get("strong_topics", [])
    topic_performance = performance_report.get("topic_performance", [])

    retrieved_context = retrieved_context or {}
    topic_materials = retrieved_context.get("topic_materials") or {}

    learning_path = []

    for item in topic_performance:
        topic_name = item["topic"]
        score = item["score"]

        # Retrieve only the material associated with this topic.
        relevant_materials = [
            chunk for chunk in (topic_materials.get(topic_name) or [])
            if isinstance(chunk, str) and chunk.strip()
        ]

        if topic_name in weak_topics:
            priority = "High"
            action = (
                f"Revise the fundamentals of {topic_name}, "
                "study the retrieved course material, "
                "and practise basic questions."
            )
        elif topic_name in strong_topics:
            priority = "Low"
            action = (
                f"Strengthen your understanding of {topic_name} "
                "through advanced practice."
            )
        else:
            priority = "Medium"
            action = (
                f"Review {topic_name} using the retrieved course "
                "material and attempt a follow-up assessment."
            )

        learning_path.append(apply_rule_objective({
            "topic": topic_name,
            "score": score,
            "priority": priority,
            "recommended_difficulty": PRIORITY_TO_DIFFICULTY[priority],
            "recommended_action": action,
            "study_material": relevant_materials
        }))

    # Highest-priority topics first, so the plan reads as a study order.
    learning_path.sort(key=lambda entry: PRIORITY_ORDER[entry["priority"]])

    learning_path, summary, source = coach_learning_path(
        learning_path, course_title, "placement check", with_objectives=True
    )

    plan = {
        "learning_path": learning_path,
        "coach_summary": summary,
        "generated_by": source,
        "llm_model": settings.LLM_MODEL if source == "llm" else None,
        "message": "Personalized learning path generated using performance and topic-specific retrieved material."
    }
    try:
        return LearningPlan.model_validate(plan).model_dump()
    except ValidationError as error:
        # The plan is still usable; never block a student's placement on a schema check.
        logger.warning("Learning plan failed schema validation (%s errors); returning it unvalidated.",
                       error.error_count())
        return plan
