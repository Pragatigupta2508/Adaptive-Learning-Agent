from collections import defaultdict


def analyze_performance(answers):
    topic_stats = defaultdict(lambda: {
        "total": 0,
        "correct": 0
    })

    for answer in answers:
        topic = answer.topic

        topic_stats[topic]["total"] += 1

        if answer.answer.strip().lower() == answer.correct_answer.strip().lower():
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

        if score < 60:
            weak_topics.append(topic)
        elif score >= 80:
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