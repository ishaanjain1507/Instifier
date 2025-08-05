import os
import sys
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.auth import router as auth_router
from api.cart import router as cart_router
from api.endpoints import router as creators_router
from api.admin import admin_routers  # Import all modular admin routers
from api.dashboard import router as dashboard_router
from api.image_proxy import router as image_proxy_router, cleanup_images_forever
from api.metrics import router as metrics_router
from api.notifications import router as notifications_router
from session_manager import refresh_instagram_session
from scraper.snapshot import run_minute_snapshots

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# Fix for Playwright on Windows
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    # 1) Instagram session refresh
    ig_u = os.getenv("IG_LOGIN_USERNAME")
    ig_p = os.getenv("IG_LOGIN_PASSWORD")
    if ig_u and ig_p:
        try:
            await refresh_instagram_session(ig_u, ig_p)
            logger.info("Instagram session refreshed on startup.")
        except Exception:
            logger.warning("Failed to refresh Instagram session on startup.")
    else:
        logger.warning("IG_LOGIN_USERNAME / IG_LOGIN_PASSWORD not set; skipping session refresh.")

    # 2) Start periodic cleanup of image cache
    asyncio.create_task(cleanup_images_forever())
    logger.info("Image-cache cleanup task started.")

    # 3) Start snapshot loop (every 600 seconds = 10 minutes)
    asyncio.create_task(run_minute_snapshots(interval_seconds=600))
    logger.info("Snapshot scheduler started (interval_seconds=600).")
    
    yield
    
    # Shutdown (if needed)
    logger.info("Application shutdown.")


app = FastAPI(lifespan=lifespan)

# --- Register routers ---
app.include_router(auth_router)
app.include_router(cart_router)
app.include_router(creators_router, prefix="/creators", tags=["Creators"])

# Register all modular admin routers
for admin_router in admin_routers:
    app.include_router(admin_router)

app.include_router(dashboard_router, tags=["Dashboard"])
app.include_router(image_proxy_router, prefix="/images", tags=["Images"])
app.include_router(metrics_router, tags=["Metrics"])
app.include_router(notifications_router, tags=["Notifications"])

# CORS (adjust allow_origins in prod)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

# Serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def read_root():
    return {
        "message": (
            "Welcome to the Instagram Creators API. "
            "Use /creators/scrape/{username} to scrape a profile, "
            "/creators to filter creators, and "
            "/creators/upload-excel to bulk upload from Excel."
        )
    }


@app.get("/health")
def health_check():
    return {"status": "ok", "message": "API is running smoothly."}


@app.get("/docs")
def get_docs():
    return {"message": "API docs available at /docs"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
