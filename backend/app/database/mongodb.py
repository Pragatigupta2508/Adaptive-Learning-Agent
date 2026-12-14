from pymongo import ASCENDING, MongoClient
from pymongo.errors import PyMongoError

from backend.app.core.config import settings

# A short server-selection timeout keeps the UI responsive when the database
# is unreachable, instead of blocking every request for the 30 s default.
client = MongoClient(
    settings.MONGODB_URL,
    serverSelectionTimeoutMS=settings.MONGODB_TIMEOUT_MS
)

database = client[settings.DATABASE_NAME]

students_collection = database["students"]
assessment_collection = database["assessment_history"]
progress_collection = database["learning_progress"]
assignments_collection = database["assignments"]
llm_usage_collection = database["llm_usage"]
app_settings_collection = database["app_settings"]


def check_database_connection():
    try:
        client.admin.command("ping")
        return True
    except PyMongoError:
        return False


def ensure_indexes():
    """Create the indexes the application queries on. Safe to call repeatedly."""
    try:
        students_collection.create_index("student_id", unique=True)
        assessment_collection.create_index(
            [("student_id", ASCENDING), ("course_id", ASCENDING), ("submitted_at", ASCENDING)]
        )
        progress_collection.create_index(
            [("student_id", ASCENDING), ("course_id", ASCENDING)]
        )
        assignments_collection.create_index(
            [("student_id", ASCENDING), ("course_id", ASCENDING), ("generated_at", ASCENDING)]
        )
        return True
    except PyMongoError:
        return False
