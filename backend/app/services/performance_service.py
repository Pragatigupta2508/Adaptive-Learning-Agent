from collections import defaultdict
from datetime import datetime, timedelta, timezone

from backend.app.core.config import (
    CAREER_ASSESSMENT_DAY,
    CAREER_DAYS_PER_WEEK,
    CAREER_STUDY_DAYS,
    COURSE_CATALOG,
    settings,
)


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


# ---------------------------------------------------------------------------
# Career path analyzer
#
# Compares where a student should be on a career path's weekly schedule with
# what they have actually mastered. Pure function: the caller passes in the
# scores, so it can be tested without a database.
# ---------------------------------------------------------------------------

def _utc(value):
    if not isinstance(value, datetime):
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _topic_status(score):
    if score is None:
        return "not_started"
    return "mastered" if score >= settings.STRONG_SCORE_THRESHOLD else "in_progress"


def analyze_career_progress(path, started_at, topic_scores, attempts, now=None):
    """Career analyzer agent: daily and weekly analysis, how far behind, what is lacking.

    path          a CAREER_PATHS entry
    started_at    when the student joined the path
    topic_scores  {(course_id, topic): {"score": float, "at": datetime}}  latest score per topic
    attempts      [{"course_id", "score", "at"}]  every placement check and practice set
    """
    now = _utc(now) or datetime.now(timezone.utc)
    started_at = _utc(started_at) or now
    target = settings.STRONG_SCORE_THRESHOLD
    weeks = path["weeks"]
    total_days = len(weeks) * CAREER_DAYS_PER_WEEK
    day_index = max(0, (now.date() - started_at.date()).days)
    finished_schedule = day_index >= total_days
    current_week = min(day_index // CAREER_DAYS_PER_WEEK + 1, len(weeks))
    day_in_week = CAREER_DAYS_PER_WEEK if finished_schedule else day_index % CAREER_DAYS_PER_WEEK + 1

    schedule, weekly = [], []
    for week in weeks:
        course = COURSE_CATALOG[week["course_id"]]
        week_start = started_at.date() + timedelta(days=(week["week"] - 1) * CAREER_DAYS_PER_WEEK)
        week_end = week_start + timedelta(days=CAREER_DAYS_PER_WEEK)
        topics = []
        for position, topic in enumerate(course["topics"][:CAREER_STUDY_DAYS]):
            record = topic_scores.get((course["id"], topic)) or {}
            score = record.get("score")
            item = {
                "week": week["week"],
                "course_id": course["id"],
                "course": course["title"],
                "topic": topic,
                "due": week_start + timedelta(days=position),
                "due_index": (week["week"] - 1) * CAREER_DAYS_PER_WEEK + position,
                "score": score,
                "status": _topic_status(score),
            }
            topics.append(item)
            schedule.append(item)

        in_window = [a for a in attempts if a.get("course_id") == course["id"]
                     and (at := _utc(a.get("at"))) and week_start <= at.date() < week_end]
        latest = max(in_window, key=lambda a: _utc(a["at"])) if in_window else None
        scored = [t["score"] for t in topics if t["score"] is not None]
        status = ("completed" if week["week"] < current_week or finished_schedule
                  else "current" if week["week"] == current_week else "upcoming")
        weekly.append({
            "week": week["week"],
            "course_id": course["id"],
            "course": course["title"],
            "focus": week["focus"],
            "starts": week_start,
            "status": status,
            "topics": topics,
            "mastered": sum(t["status"] == "mastered" for t in topics),
            "total": len(topics),
            "average_score": round(sum(scored) / len(scored), 1) if scored else None,
            "assessment_taken": latest is not None,
            "assessment_score": latest.get("score") if latest else None,
            "assessment_due": week_start + timedelta(days=CAREER_ASSESSMENT_DAY - 1),
        })

    due = [t for t in schedule if t["due_index"] <= day_index]
    lacking = [t for t in due if t["status"] != "mastered"]
    ahead = [t for t in schedule if t["due_index"] > day_index and t["status"] == "mastered"]
    mastered = sum(t["status"] == "mastered" for t in schedule)

    if lacking:
        status = "behind"
    elif ahead:
        status = "ahead"
    else:
        status = "on_track"

    # ---- daily analysis
    this_week = weekly[current_week - 1]
    if finished_schedule:
        task = {"kind": "review", "title": "Schedule complete: close any remaining gaps"}
    elif day_in_week <= CAREER_STUDY_DAYS and day_in_week <= len(this_week["topics"]):
        topic = this_week["topics"][day_in_week - 1]
        task = {"kind": "study", "title": f"Study {topic['topic']}", "topic": topic["topic"],
                "course_id": topic["course_id"], "course": topic["course"],
                "score": topic["score"], "status": topic["status"]}
    elif day_in_week == CAREER_ASSESSMENT_DAY:
        task = {"kind": "assessment", "title": f"Weekly assessment: {this_week['course']}",
                "course_id": this_week["course_id"], "course": this_week["course"],
                "status": "done" if this_week["assessment_taken"] else "pending"}
    else:
        task = {"kind": "review", "title": f"Review week {current_week}",
                "course_id": this_week["course_id"], "course": this_week["course"]}

    today = now.date()
    today_attempts = [a for a in attempts if (at := _utc(a.get("at"))) and at.date() == today]
    today_topics = sorted({topic for (course_id, topic), record in topic_scores.items()
                           if (at := _utc(record.get("at"))) and at.date() == today})

    return {
        "path_id": path["id"],
        "title": path["title"],
        "started_at": started_at,
        "day": min(day_index + 1, total_days),
        "total_days": total_days,
        "week": current_week,
        "day_in_week": day_in_week,
        "total_weeks": len(weeks),
        "status": status,
        "days_behind": len(lacking),
        "topics_ahead": len(ahead),
        "progress_pct": round(100 * mastered / len(schedule), 1) if schedule else 0,
        "expected_pct": round(100 * len(due) / len(schedule), 1) if schedule else 0,
        "mastered": mastered,
        "total_topics": len(schedule),
        "target_score": target,
        "today": {
            "task": task,
            "attempts": len(today_attempts),
            "best_score": max((a.get("score") or 0 for a in today_attempts), default=None),
            "topics_practised": today_topics,
        },
        "weekly": weekly,
        "lacking": [{
            "week": t["week"], "course_id": t["course_id"], "course": t["course"], "topic": t["topic"],
            "due": t["due"], "score": t["score"], "status": t["status"],
            "gap": round(target - (t["score"] or 0), 1),
        } for t in lacking],
    }
