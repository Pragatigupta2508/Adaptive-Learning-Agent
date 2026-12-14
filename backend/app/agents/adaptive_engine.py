from backend.app.core.config import settings
from backend.app.agents.curriculum_planner import PRIORITY_ORDER, apply_rule_objective, coach_learning_path


def adapt_learning_path(evaluation_result, previous_learning_path=None, course_title="this course"):
    """Adaptive engine agent: re-prioritise topics from the latest evaluation.

    Study material and learning objectives from the previous learning path
    are carried over, so the adapted path keeps the retrieved course content
    and each module's objective. Plans saved before objectives existed get a
    rule-based objective from their study material.
    """
    topic_feedback = evaluation_result.get("topic_feedback", [])

    previous = {
        item.get("topic"): item
        for item in (previous_learning_path or [])
        if isinstance(item, dict)
    }

    updated_path = []

    for item in topic_feedback:
        topic = item.get("topic")
        score = item.get("score", 0)

        if not topic:
            continue

        if score < settings.WEAK_SCORE_THRESHOLD:
            priority = "High"
            difficulty = "easy"
            action = "Revisit fundamentals and solve basic questions."

        elif score < settings.STRONG_SCORE_THRESHOLD:
            priority = "Medium"
            difficulty = "medium"
            action = "Practice more questions to strengthen understanding."

        else:
            priority = "Low"
            difficulty = "hard"
            action = "Progress to advanced concepts and challenging questions."

        earlier = previous.get(topic, {})
        module = {
            "topic": topic,
            "score": score,
            "priority": priority,
            "recommended_difficulty": difficulty,
            "recommended_action": action,
            "study_material": earlier.get("study_material") or []
        }
        if earlier.get("objective_source") in ("llm", "course_notes", "unavailable"):
            module["learning_objective"] = earlier.get("learning_objective")
            module["objective_source"] = earlier["objective_source"]
        else:
            module = apply_rule_objective(module)
        updated_path.append(module)

    # Weakest topics first, matching the curriculum planner's ordering.
    updated_path.sort(key=lambda entry: PRIORITY_ORDER[entry["priority"]])

    mistakes = [
        f"{item.get('topic')}: {item.get('question')} (answered {item.get('submitted_answer')}, "
        f"correct {item.get('correct_answer')})"
        for item in evaluation_result.get("results", [])
        if not item.get("is_correct")
    ]
    updated_path, summary, source = coach_learning_path(
        updated_path, course_title, "latest practice set", mistakes
    )

    return {
        "updated_learning_path": updated_path,
        "coach_summary": summary,
        "generated_by": source,
        "llm_model": settings.LLM_MODEL if source == "llm" else None,
        "message": "Curriculum successfully adapted using student performance."
    }
