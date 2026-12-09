from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from backend.app.core.config import settings

client = MongoClient(settings.MONGODB_URL)

database = client[settings.DATABASE_NAME]

students_collection = database["students"]
assessment_collection = database["assessment_history"]
progress_collection = database["learning_progress"]
assignments_collection = database["assignments"]


def check_database_connection():
    try:
        client.admin.command("ping")
        return True
    except ConnectionFailure:
        return False