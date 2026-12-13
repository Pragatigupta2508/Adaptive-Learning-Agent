from collections import defaultdict

from backend.app.core.config import settings


def is_correct_answer(answer, correct_answer):
    return str(answer).strip().lower() == str(correct_answer).strip().lower()


def analyze_performance(answers):
    """Performance Analyzer agent: score each topic and classify strengths and gaps."""
    topic_stats = defaultdict(lambda: {
        "total": 0,
        "correct": 0
    })

    for answer in answers:
        topic = answer.topic

        topic_stats[topic]["total"] += 1

        if is_correct_answer(answer.answer, answer.correct_answer):
            topic_stats[topic]["correct"] += 1

    topic_performance = []
    weak_topics = []
    strong_topics = []

    total_questions = 0
    total_correct = 0

    for topic, stats in topic_stats.items():
        total = stats["total"]
        correct = stats["correct"]

        score = (correct / total) * 100

        total_questions += total
        total_correct += correct

        topic_performance.append({
            "topic": topic,
            "score": round(score, 2),
            "total_questions": total,
            "correct_answers": correct
        })

        if score < settings.WEAK_SCORE_THRESHOLD:
            weak_topics.append(topic)
        elif score >= settings.STRONG_SCORE_THRESHOLD:
            strong_topics.append(topic)

    overall_score = (
        (total_correct / total_questions) * 100
        if total_questions else 0
    )

    return {
        "overall_score": round(overall_score, 2),
        "topic_performance": topic_performance,
        "weak_topics": weak_topics,
        "strong_topics": strong_topics
    }
