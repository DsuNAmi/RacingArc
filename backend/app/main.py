from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import router as tasks_router
from app.core.config import API_PREFIX, DATA_DIR, ensure_directories


ensure_directories()

app = FastAPI(title="RacingArc API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(tasks_router, prefix=API_PREFIX)
app.mount("/artifacts", StaticFiles(directory=DATA_DIR), name="artifacts")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
