"""
Point d'entrée FastAPI de CyberWatch AI.
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from app.config import get_settings
from app.database import init_db
from app.routers import articles, dashboard, sources

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("cyberwatch")

settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    logger.info("CyberWatch AI démarré (env=%s)", settings.environment)
    yield
    logger.info("CyberWatch AI arrêté")


app = FastAPI(
    title="CyberWatch AI",
    description="Plateforme de veille cybersécurité autonome",
    version="0.1.0",
    lifespan=lifespan,
)

limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.api_rate_limit_per_minute}/minute"])
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.environment == "development" else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(articles.router)
app.include_router(sources.router)
app.include_router(dashboard.router)


@app.get("/")
async def root():
    return {"name": "CyberWatch AI", "status": "running", "version": "0.1.0"}


@app.get("/health")
async def health():
    return {"status": "ok"}
