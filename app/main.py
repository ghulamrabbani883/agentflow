
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.core.config import settings
from app.core.logging import get_logger, setup_logging


setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("%s API starting", settings.APP_NAME)

    yield

    logger.info("%s API shutting down", settings.APP_NAME)


app = FastAPI(
    title="AgentFlow API",
    description=(
        "Multi-Agent AI Research Assistant powered by "
        "LangGraph, Gemini, and Tavily."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(router)


@app.get("/", tags=["Root"])
def root():
    return {
        "application": settings.APP_NAME,
        "message": "Welcome to AgentFlow API",
        "docs": "/docs",
        "health": "/api/health",
    }
