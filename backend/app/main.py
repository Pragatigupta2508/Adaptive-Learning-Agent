
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import router
from backend.app.database.mongodb import check_database_connection
from backend.app.services.knowledge_base import collection, ingest_materials


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing Adaptive Learning Agent...")

    if collection.count() == 0:
        print("Course knowledge base is empty. Ingesting materials...")
        count = ingest_materials()
        print(f"Knowledge base initialized with {count} chunks.")
    else:
        print(f"Knowledge base already contains {collection.count()} chunks.")

    yield

    print("Adaptive Learning Agent shutting down.")


app = FastAPI(
    title="Adaptive Learning Agent API",
    description="Multi-agent AI system for personalized learning",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def home():
    return {
        "message": "Adaptive Learning Agent API",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "application": "Adaptive Learning Agent"
    }


@app.get("/database/health")
def database_health():
    connected = check_database_connection()

    return {
        "database": "MongoDB",
        "status": "connected" if connected else "disconnected"
    }
