from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    MONGODB_URL: str
    DATABASE_NAME: str = "adaptive_learning"

    # Milliseconds to wait for MongoDB before reporting it unavailable.
    MONGODB_TIMEOUT_MS: int = 5000

    # Score thresholds shared by every agent, so "weak" and "strong"
    # mean the same thing in analysis, planning, evaluation and adaptation.
    WEAK_SCORE_THRESHOLD: float = 60
    STRONG_SCORE_THRESHOLD: float = 80

    # Knowledge retrieval
    RETRIEVAL_RESULTS_PER_TOPIC: int = 2
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # LLM coach (Google Gemini, free tier, through its OpenAI-compatible API).
    # Leave LLM_API_KEY empty to run without the LLM: the agents then use
    # their rule-based wording, so the app always works.
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gemini-flash-lite-latest"
    LLM_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    LLM_TIMEOUT_SECONDS: float = 15
    LLM_MAX_OUTPUT_TOKENS: int = 900
    # Budget guards, kept well under the free-tier limits so quota never runs out.
    LLM_MAX_REQUESTS_PER_DAY: int = 300
    LLM_MIN_SECONDS_BETWEEN_REQUESTS: float = 5

    # Admin panel. Sign-in stays disabled until ADMIN_PASSWORD is set in
    # .env or Streamlit secrets, so no default password ships with the code.
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = ""

    @field_validator("LLM_TIMEOUT_SECONDS", "LLM_MAX_OUTPUT_TOKENS",
                     "LLM_MAX_REQUESTS_PER_DAY", "LLM_MIN_SECONDS_BETWEEN_REQUESTS", mode="before")
    @classmethod
    def _llm_number_or_default(cls, value, info):
        # A mistyped LLM setting must never stop the app: use the default instead.
        try:
            number = float(value)
            if number < 0:
                raise ValueError
            return int(number) if cls.model_fields[info.field_name].annotation is int else number
        except (TypeError, ValueError):
            return cls.model_fields[info.field_name].default

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()


# ---------------------------------------------------------------------------
# Course catalog
#
# Every course follows the same structure as the original Python course:
# five topics, a matching section per topic in
# data/course_materials/course_catalog.txt, and a question bank in
# backend/app/agents/assignment_generator.py.
# ---------------------------------------------------------------------------

DEFAULT_COURSE_ID = "python"

COURSE_CATALOG = {
    "python": {
        "id": "python",
        "title": "Python Programming",
        "code": "PY 101",
        "tagline": "Write clear, working Python from first principles.",
        "description": (
            "Variables, control flow, functions, lists and object-oriented "
            "design: the foundation every Python developer relies on."
        ),
        "level": "Beginner",
        "duration": "6 hours",
        "topics": ["Variables", "Loops", "Functions", "Lists", "OOP"],
    },
    "sql": {
        "id": "sql",
        "title": "SQL and Relational Databases",
        "code": "DB 110",
        "tagline": "Ask precise questions of structured data.",
        "description": (
            "Query, filter, join and aggregate relational data, and design "
            "tables that stay consistent as they grow."
        ),
        "level": "Beginner",
        "duration": "5 hours",
        "topics": ["Queries", "Filtering", "Joins", "Aggregation", "Database Design"],
    },
    "web": {
        "id": "web",
        "title": "Web Development Fundamentals",
        "code": "WEB 120",
        "tagline": "Understand how a web page is built and delivered.",
        "description": (
            "Structure with HTML, style with CSS, add behaviour with "
            "JavaScript and the DOM, and learn how HTTP moves it all."
        ),
        "level": "Beginner",
        "duration": "6 hours",
        "topics": ["HTML", "CSS", "JavaScript", "DOM", "HTTP"],
    },
    "dsa": {
        "id": "dsa",
        "title": "Data Structures and Algorithms",
        "code": "CS 201",
        "tagline": "Choose the right structure and reason about cost.",
        "description": (
            "Big-O analysis, arrays, stacks, queues, linked lists and the "
            "classic searching and sorting algorithms."
        ),
        "level": "Intermediate",
        "duration": "8 hours",
        "topics": ["Complexity", "Arrays", "Stacks and Queues", "Linked Lists", "Sorting and Searching"],
    },
    "ml": {
        "id": "ml",
        "title": "Machine Learning Foundations",
        "code": "ML 150",
        "tagline": "Build intuition for how models learn from data.",
        "description": (
            "Prepare data, train supervised models, evaluate them honestly, "
            "control overfitting and discover structure with clustering."
        ),
        "level": "Intermediate",
        "duration": "7 hours",
        "topics": ["Data Preparation", "Supervised Learning", "Model Evaluation", "Overfitting", "Clustering"],
    },
    "stats": {
        "id": "stats",
        "title": "Math and Statistics for ML",
        "code": "ST 130",
        "tagline": "The maths every model quietly relies on.",
        "description": (
            "Summarise data, reason with probability and distributions, test "
            "hypotheses and work with the vectors and matrices behind ML."
        ),
        "level": "Beginner",
        "duration": "6 hours",
        "topics": ["Descriptive Statistics", "Probability", "Distributions", "Hypothesis Testing", "Linear Algebra"],
    },
}


# ---------------------------------------------------------------------------
# Career paths
#
# A career path is a weekly schedule over the courses above. Each week covers
# one course: days 1-5 study one topic each, day 6 is the weekly assessment
# (a placement check or practice set in that course) and day 7 is review.
# ---------------------------------------------------------------------------

CAREER_DAYS_PER_WEEK = 7
CAREER_STUDY_DAYS = 5          # one topic per study day
CAREER_ASSESSMENT_DAY = 6

CAREER_PATHS = {
    "ml_scientist": {
        "id": "ml_scientist",
        "title": "ML Scientist",
        "tagline": "From Python to machine learning in five weeks.",
        "weeks": [
            {"week": 1, "course_id": "python", "focus": "Programming foundations"},
            {"week": 2, "course_id": "stats", "focus": "Maths and statistics"},
            {"week": 3, "course_id": "sql", "focus": "Working with data"},
            {"week": 4, "course_id": "dsa", "focus": "Algorithms and complexity"},
            {"week": 5, "course_id": "ml", "focus": "Machine learning"},
        ],
    },
}


def get_course(course_id):
    """Return a course from the catalog or raise ValueError if it is unknown."""
    course = COURSE_CATALOG.get(course_id)

    if not course:
        raise ValueError(f"Unknown course: {course_id}")

    return course
