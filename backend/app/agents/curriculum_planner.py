PRIORITY_TO_DIFFICULTY = {
    "High": "easy",
    "Medium": "medium",
    "Low": "hard"
}


def create_learning_path(performance_report, retrieved_context=None):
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
    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    learning_path.sort(key=lambda entry: priority_order[entry["priority"]])

    return {
        "learning_path": learning_path,
        "message": "Personalized learning path generated using performance and topic-specific retrieved material."
    }
