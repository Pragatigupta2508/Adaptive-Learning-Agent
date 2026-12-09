def evaluate_assignment(submitted_answers, assignment_questions):
    question_map = {
        q["question_id"]: q
        for q in assignment_questions
    }

    results = []
    topic_stats = {}

    for submission in submitted_answers:
        question = question_map.get(submission["question_id"])

        if not question:
            continue

        is_correct = (
            submission["answer"].strip().lower()
            == question["correct_answer"].strip().lower()
        )

        topic = question["topic"]

        if topic not in topic_stats:
            topic_stats[topic] = {
                "total": 0,
                "correct": 0
            }

        topic_stats[topic]["total"] += 1

        if is_correct:
            topic_stats[topic]["correct"] += 1

        results.append({
            "question_id": submission["question_id"],
            "topic": topic,
            "submitted_answer": submission["answer"],
            "correct_answer": question["correct_answer"],
            "is_correct": is_correct,
            "explanation": question["explanation"]
        })

    total = len(results)
    correct = sum(1 for item in results if item["is_correct"])

    topic_feedback = []

    for topic, stats in topic_stats.items():
        score = (stats["correct"] / stats["total"]) * 100

        topic_feedback.append({
            "topic": topic,
            "score": round(score, 2),
            "recommendation": (
                "Continue to advanced practice"
                if score >= 80
                else "Revise this topic and attempt more questions"
            )
        })

    return {
        "total_questions": total,
        "correct_answers": correct,
        "score": round((correct / total) * 100, 2) if total else 0,
        "results": results,
        "topic_feedback": topic_feedback
    }