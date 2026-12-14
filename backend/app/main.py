import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import router
from backend.app.database.mongodb import check_database_connection, ensure_indexes
from backend.app.services.knowledge_base import ensure_knowledge_base

APP_NAME = "Adaptive Learning Agent"
APP_VERSION = "1.1.0"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("adaptive_learning")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing %s...", APP_NAME)

    try:
        count, rebuilt = ensure_knowledge_base()
        if rebuilt:
            logger.info("Knowledge base (re)built with %s chunks.", count)
        else:
            logger.info("Knowledge base up to date with %s chunks.", count)
    except Exception as error:
        logger.warning("Knowledge base unavailable (%s); plans will use rules without course notes.",
                       type(error).__name__)

    if not ensure_indexes():
        logger.warning("Could not create MongoDB indexes; is the database reachable?")

    yield

    logger.info("%s shutting down.", APP_NAME)


app = FastAPI(
    title=f"{APP_NAME} API",
    description="Multi-agent AI system for personalized learning",
    version=APP_VERSION,
    lifespan=lifespan
)

# Wildcard origins cannot be combined with credentials under the CORS spec,
# and this API does not use cookies, so credentials stay disabled.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def home():
    return {
        "message": f"{APP_NAME} API",
        "status": "running",
        "version": APP_VERSION
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "application": APP_NAME
    }


@app.get("/database/health")
def database_health():
    connected = check_database_connection()

    return {
        "database": "MongoDB",
        "status": "connected" if connected else "disconnected"
    }
