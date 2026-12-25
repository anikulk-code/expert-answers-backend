from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os
import threading
import time

from app.routers import answers, tags, usage
from app.services.usage_service import start_usage_tracking

load_dotenv()


def _warm_tags_cache():
    t0 = time.monotonic()
    print("[explore] lifespan warmup thread start")
    try:
        tags.warm_tags_cache()
        print(f"[explore] lifespan warmup thread ok ms={(time.monotonic() - t0) * 1000:.0f}")
    except Exception as e:
        print(
            f"[explore] lifespan warmup failed after_ms={(time.monotonic() - t0) * 1000:.0f}: {e}"
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_usage_tracking()
    threading.Thread(target=_warm_tags_cache, daemon=True).start()
    yield


app = FastAPI(
    title="Expert Answers API",
    description="API for retrieving expert answers from YouTube video segments",
    version="0.1.1",  # Updated for Azure deployment
    lifespan=lifespan,
)

# CORS middleware
# Allow origins from environment variable or default to all for development
allowed_origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(answers.router, prefix="/api", tags=["answers"])
app.include_router(tags.router, prefix="/api", tags=["tags"])
app.include_router(usage.router, prefix="/api", tags=["usage"])

@app.get("/")
async def root():
    return {
        "message": "Expert Answers API",
        "version": "0.1.0",
        "docs": "/docs"
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}

