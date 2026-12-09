from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    MONGODB_URL: str = "mongodb://127.0.0.1:27017/?replicaSet=rs0"
    DATABASE_NAME: str = "adaptive_learning"


settings = Settings()