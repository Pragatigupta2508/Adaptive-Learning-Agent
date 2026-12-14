import logging

from backend.app.core.config import settings
from backend.app.services.knowledge_base import generate_json, llm_enabled

PRIORITY_TO_DIFFICULTY = {
    "High": "easy",
    "Medium": "medium",
    "Low": "hard"
}


logger = logging.getLogger(__name__)

PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}

COACH_SYSTEM_PROMPT = (
    "You are the LLM coach inside an adaptive learning app. "
    "Using only the scores and course notes given, write brief, specific, encouraging study advice. "
    "Reply with JSON only, no markdown: "
    '{"summary": "<2 sentences for the student>", '
    '"topics": [{"topic": "<topic name exactly as given>", "action": "<one concrete next step, max 30 words>"}]}'
)


def coach_learning_path(learning_path, course_title="this course", stage="placement check", mistakes=None):
    """LLM coach: personalise the advice for a whole path in ONE request.

    Rewrites each topic's recommended_action and returns a short summary.
    Priorities, difficulty and scores stay rule-based, so grading and question
    selection never depend on the LLM. Returns (path, summary, source).
    Any problem with the LLM returns the rule-based path unchanged.
    """
    if not learning_path or not llm_enabled():
        return learning_path, None, "rules"

    try:
        return _coach(learning_path, course_title, stage, mistakes)
    except Exception as error:
        logger.warning("LLM coach failed (%s); using rule-based advice.", error)
        return learning_path, None, "rules"


def _coach(learning_path, course_title, stage, mistakes):
    lines = []
    for item in learning_path:
        notes = " ".join((item.get("study_material") or [])[:1])[:350]
        lines.append(
            f"- {item['topic']}: score {item.get('score', 0)}%, priority {item.get('priority')}"
            + (f"; notes: {notes}" if notes else "")
        )

    prompt = f"Course: {course_title}\nStage: after the student's {stage}\nTopics:\n" + "\n".join(lines)
    if mistakes:
        prompt += "\nQuestions answered wrongly:\n" + "\n".join(f"- {m}" for m in mistakes[:5])

    result = generate_json(COACH_SYSTEM_PROMPT, prompt)
    if not isinstance(result, dict):
        return learning_path, None, "rules"

    topics = result.get("topics")
    actions = {}
    for entry in topics if isinstance(topics, list) else []:
        if (isinstance(entry, dict) and isinstance(entry.get("topic"), str)
                and isinstance(entry.get("action"), str) and entry["action"].strip()):
            actions[entry["topic"].strip().lower()] = entry["action"].strip()[:300]

    coached = []
    for item in learning_path:
        action = actions.get(item["topic"].lower())
        coached.append({**item, "recommended_action": action} if action else item)

    summary = result.get("summary")
    summary = summary.strip()[:500] if isinstance(summary, str) and summary.strip() else None
    source = "llm" if (actions or summary) else "rules"
    return coached, summary, source


def create_learning_path(performance_report, retrieved_context=None, course_title="this course"):
    """Curriculum planner agent: turn a performance report into an ordered study plan."""
    weak_topics = performance_report.get("weak_topics", [])
    strong_topics = performance_report.get("strong_topics", [])
    topic_performance = performance_report.get("topic_performance", [])

    retrieved_context = retrieved_context or {}
    topic_materials = retrieved_context.get("topic_materials", {})

    learning_path = []

    for item in topic_performance:
        topic_name = item["topic"]
        score = item["score"]

        # Retrieve only the material associated with this topic.
        relevant_materials = topic_materials.get(topic_name, [])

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

        learning_path.append({
            "topic": topic_name,
            "score": score,
            "priority": priority,
            "recommended_difficulty": PRIORITY_TO_DIFFICULTY[priority],
            "recommended_action": action,
            "study_material": relevant_materials
        })

    # Highest-priority topics first, so the plan reads as a study order.
    learning_path.sort(key=lambda entry: PRIORITY_ORDER[entry["priority"]])

    learning_path, summary, source = coach_learning_path(learning_path, course_title, "placement check")

    return {
        "learning_path": learning_path,
        "coach_summary": summary,
        "generated_by": source,
        "llm_model": settings.LLM_MODEL if source == "llm" else None,
        "message": "Personalized learning path generated using performance and topic-specific retrieved material."
    }
