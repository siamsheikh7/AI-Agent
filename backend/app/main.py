
import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.prediction import router as prediction_router
from app.api.routes.agent import router as agent_router
from app.api.routes.knowledge import router as knowledge_router
from app.api.routes.health import router as health_router


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)


app = FastAPI(
    title="NephroAI – CKD Medical AI Agent API",
    description=(
        "Evidence-based AI research assistant for Chronic Kidney Disease. "
        "Provides hybrid RAG retrieval, LLM generation, and ML prediction. "
        "For research and educational support only. Not a clinical device."
    ),
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

configured_origins = os.getenv(
    "CORS_ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)
allowed_origins = [
    origin.strip()
    for origin in configured_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(prediction_router)
app.include_router(agent_router)
app.include_router(knowledge_router)


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "NephroAI CKD AI Agent API is running",
        "version": "2.0.0",
        "docs": "/api/docs",
        "health": "/api/v1/health",
        "status": "ok",
    }


@app.on_event("startup")
async def on_startup():
    logger.info("NephroAI backend starting up...")


@app.on_event("shutdown")
async def on_shutdown():
    logger.info("NephroAI backend shutting down.")
