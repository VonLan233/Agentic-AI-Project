"""FastAPI application for the Requirements Analysis Agent.

Provides REST endpoints and WebSocket support for analyzing
software requirements from text, documents, and audio.

Run with: uvicorn src.api.main:app --reload --port 8000
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import router
from src.api.edit_routes import router as edit_router
from src.api.export_routes import router as export_router
from src.api.translate_routes import router as translate_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = FastAPI(
    title="Requirements Analysis AI Agent",
    description=(
        "AI-powered agent that automatically translates, structures, "
        "classifies, and quality-checks software requirements."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

app.include_router(router, prefix="/api/v1")
app.include_router(edit_router, prefix="/api/v1")
app.include_router(export_router, prefix="/api/v1")
app.include_router(translate_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "0.1.0"}
