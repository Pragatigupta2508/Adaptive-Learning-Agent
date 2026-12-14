"""ML Scientist career path: schedule, daily and weekly analysis, how far behind.
The analyzer is a pure function, so no database or network is needed."""
from datetime import datetime, timedelta, timezone

import pytest

from backend.app.core.config import CAREER_PATHS, COURSE_CATALOG
from backend.app.services.performance_service import analyze_career_progress

PATH = CAREER_PATHS["ml_scientist"]
START = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)


def day(n, hour=12):
    """Datetime on day n of the path (day 1 = start day)."""
    return START + timedelta(days=n - 1, hours=hour - 9)


def scores(*items):
    """scores(("python", "Variables", 90, day(1)), ...) -> topic_scores dict."""
    return {(course, topic): {"score": score, "at": at} for course, topic, score, at in items}


# ------------------------------------------------------------- schedule

def test_path_covers_five_weeks_and_the_new_stats_course():
    assert [w["course_id"] for w in PATH["weeks"]] == ["python", "stats", "sql", "dsa", "ml"]
    assert COURSE_CATALOG["stats"]["topics"] == [
        "Descriptive Statistics", "Probability", "Distributions", "Hypothesis Testing", "Linear Algebra"]


def test_stats_course_has_full_question_bank_and_notes():
    from pathlib import Path
    from backend.app.agents.assignment_generator import QUESTION_BANK, build_diagnostic

    for topic in COURSE_CATALOG["stats"]["topics"]:
        levels = QUESTION_BANK["stats"][topic]
        assert len(levels["diagnostic"]) == 1
        assert all(len(levels[level]) == 2 for level in ("easy", "medium", "hard"))
        for question in sum(levels.values(), []):
            assert question["correct_answer"] in question["options"]
    assert len(build_diagnostic("stats")) == 5

    notes = (Path(__file__).resolve().parents[1] / "data" / "course_materials" / "course_catalog.txt").read_text(encoding="utf-8")
    assert "COURSE: stats" in notes
    for topic in COURSE_CATALOG["stats"]["topics"]:
        assert f": {topic.upper()}" in notes


# ---------------------------------------------------------- normal cases

def test_day_one_with_no_activity():
    report = analyze_career_progress(PATH, START, {}, [], now=day(1))

    assert (report["week"], report["day_in_week"], report["day"]) == (1, 1, 1)
    assert report["today"]["task"]["title"] == "Study Variables"
    assert report["status"] == "behind" and report["days_behind"] == 1, "today's topic is due and not mastered"
    assert report["expected_pct"] == 4.0 and report["progress_pct"] == 0


def test_on_track_when_every_due_topic_is_mastered():
    topic_scores = scores(("python", "Variables", 100, day(1)), ("python", "Loops", 80, day(2)))
    report = analyze_career_progress(PATH, START, topic_scores, [], now=day(2))

    assert report["status"] == "on_track" and report["days_behind"] == 0
    assert report["lacking"] == []


def test_behind_lists_what_is_lacking_oldest_first():
    topic_scores = scores(("python", "Variables", 100, day(1)), ("python", "Loops", 40, day(2)))
    report = analyze_career_progress(PATH, START, topic_scores, [], now=day(4))

    assert report["status"] == "behind" and report["days_behind"] == 3
    assert [g["topic"] for g in report["lacking"]] == ["Loops", "Functions", "Lists"]
    loops = report["lacking"][0]
    assert loops["score"] == 40 and loops["gap"] == 40 and loops["status"] == "in_progress"
    assert report["lacking"][1]["score"] is None and report["lacking"][1]["status"] == "not_started"


def test_ahead_when_future_topics_are_mastered():
    topic_scores = scores(*[("python", t, 100, day(1)) for t in COURSE_CATALOG["python"]["topics"]])
    report = analyze_career_progress(PATH, START, topic_scores, [], now=day(1))

    assert report["status"] == "ahead" and report["topics_ahead"] == 4
    assert report["progress_pct"] == 20.0


def test_weekly_analysis_and_assessment_window():
    attempts = [
        {"course_id": "python", "score": 60, "at": day(6)},
        {"course_id": "python", "score": 90, "at": day(6, hour=15)},
        {"course_id": "python", "score": 100, "at": day(9)},  # week 2: not this week's assessment
    ]
    report = analyze_career_progress(PATH, START, {}, attempts, now=day(9))
    week1, week2, week3 = report["weekly"][:3]

    assert week1["status"] == "completed" and week1["assessment_taken"] and week1["assessment_score"] == 90
    assert week2["status"] == "current" and not week2["assessment_taken"]
    assert week3["status"] == "upcoming"
    assert report["week"] == 2 and report["day_in_week"] == 2
    assert report["today"]["task"]["title"] == "Study Probability"


def test_daily_analysis_counts_today_only():
    topic_scores = scores(("python", "Variables", 100, day(1)), ("python", "Loops", 70, day(2)))
    attempts = [{"course_id": "python", "score": 50, "at": day(1)}, {"course_id": "python", "score": 70, "at": day(2)}]
    today = analyze_career_progress(PATH, START, topic_scores, attempts, now=day(2, hour=20))["today"]

    assert today["attempts"] == 1 and today["best_score"] == 70
    assert today["topics_practised"] == ["Loops"]
    assert today["task"]["status"] == "in_progress"


@pytest.mark.parametrize("day_number, kind", [(5, "study"), (6, "assessment"), (7, "review"), (8, "study")])
def test_task_kind_by_day_of_week(day_number, kind):
    report = analyze_career_progress(PATH, START, {}, [], now=day(day_number))
    assert report["today"]["task"]["kind"] == kind


# --------------------------------------------------------- boundary cases

def test_after_the_schedule_ends():
    report = analyze_career_progress(PATH, START, {}, [], now=day(60))
    assert report["day"] == report["total_days"] == 35
    assert report["week"] == 5 and report["today"]["task"]["kind"] == "review"
    assert report["days_behind"] == 25 and report["expected_pct"] == 100
    assert all(w["status"] == "completed" for w in report["weekly"])


def test_threshold_exactly_80_counts_as_mastered():
    report = analyze_career_progress(PATH, START, scores(("python", "Variables", 80, day(1))), [], now=day(1))
    assert report["days_behind"] == 0
    report = analyze_career_progress(PATH, START, scores(("python", "Variables", 79.9, day(1))), [], now=day(1))
    assert report["days_behind"] == 1


def test_naive_datetimes_from_mongo_and_missing_start():
    naive_start = START.replace(tzinfo=None)
    report = analyze_career_progress(PATH, naive_start, {}, [{"course_id": "python", "score": 50, "at": naive_start}], now=day(1))
    assert report["today"]["attempts"] == 1

    report = analyze_career_progress(PATH, None, {}, [{"course_id": "python", "score": 50, "at": None}], now=day(1))
    assert report["day"] == 1 and report["today"]["attempts"] == 0


def test_start_in_the_future_is_treated_as_day_one():
    report = analyze_career_progress(PATH, day(3), {}, [], now=day(1))
    assert report["day"] == 1 and report["week"] == 1
