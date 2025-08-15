from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from app.infra.db import init_db
from app.api.routes.events import router as events_router
from app.api.routes.calendar import router as calendar_router
from app.api.routes.webhooks import router as webhooks_router
from app.services.reminder import start_scheduler_and_load, shutdown_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Load environment and init resources
    load_dotenv()
    init_db()
    start_scheduler_and_load()
    try:
        yield
    finally:
        shutdown_scheduler()


app = FastAPI(
    title="Freelancer's Focus Calendar",
    version="0.1.0",
    description="A lightweight schedule & todo management API for freelancers with webhooks and Google Calendar sync.",
    lifespan=lifespan,
)

# Basic CORS (adjust in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(events_router)
app.include_router(calendar_router)
app.include_router(webhooks_router)


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}