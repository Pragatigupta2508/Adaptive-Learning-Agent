from backend.app.core.config import settings
from backend.app.services.performance_service import is_correct_answer


def evaluate_assignment(submitted_answers, assignment_questions):
    """Evaluation agent: grade a submitted assignment and summarise it by topic."""
    question_map = {
        q["question_id"]: q
        for q in assignment_questions
    }

    results = []
    topic_stats = {}

    for submission in submitted_answers:
        question = question_map.get(submission.get("question_id"))

        if not question:
            continue

        submitted = submission.get("answer") or ""
        is_correct = is_correct_answer(submitted, question["correct_answer"])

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
            "question": question.get("question", ""),
            "topic": topic,
            "difficulty": question.get("difficulty", "medium"),
            "submitted_answer": submitted,
            "correct_answer": question["correct_answer"],
            "is_correct": is_correct,
            "explanation": question.get("explanation", "")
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
                if score >= settings.STRONG_SCORE_THRESHOLD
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
