def adapt_learning_path(evaluation_result):
    topic_feedback = evaluation_result.get("topic_feedback", [])

    updated_path = []

    for item in topic_feedback:
        topic = item["topic"]
        score = item["score"]

        if score < 60:
            priority = "High"
            difficulty = "easy"
            action = "Revisit fundamentals and solve basic questions."

        elif score < 80:
            priority = "Medium"
            difficulty = "medium"
            action = "Practice more questions to strengthen understanding."

        else:
            priority = "Low"
            difficulty = "hard"
            action = "Progress to advanced concepts and challenging questions."

        updated_path.append({
            "topic": topic,
            "score": score,
            "priority": priority,
            "recommended_difficulty": difficulty,
            "recommended_action": action
        })

    return {
        "updated_learning_path": updated_path,
        "message": "Curriculum successfully adapted using student performance."
    }