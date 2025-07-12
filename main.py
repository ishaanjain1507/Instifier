import os
import sys
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from api.endpoints import router as creators_router
from api.auth import router as auth_router
from api.cart import router as cart_router
from api.admin import router as admin_router
from api.image_proxy import router as image_proxy_router
from api.image_proxy import cleanup_images_forever
from database.mongo import creators_collection, users_collection, carts_collection
from api.metrics import router as metrics_router         
from scraper.snapshot import run_daily_snapshot
from session_manager import refresh_instagram_session
import logging
logger = logging.getLogger(__name__)

# ✅ Fix for Playwright subprocess issue on Windows
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

app = FastAPI()
app.include_router(auth_router)
app.include_router(cart_router)  # mounts /cart/add and /cart/view
app.include_router(creators_router, prefix="/creators", tags=["Creators"])
app.include_router(admin_router, prefix="/admin", tags=["Admin"])
app.include_router(image_proxy_router, prefix="/images", tags=["Images"])
app.include_router(metrics_router)

# ✅ CORS fix for Swagger UI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In prod, replace with your domain like ["https://instifier.in"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API router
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
    return {"message": "API documentation is available at /docs."}

@app.on_event("startup")
async def _on_startup():
    ig_user = os.getenv("IG_LOGIN_USERNAME")
    ig_pass = os.getenv("IG_LOGIN_PASSWORD")
    if ig_user and ig_pass:
        try:
            new_session = await refresh_instagram_session(ig_user, ig_pass)
            logger.info("Instagram session refreshed on startup.")
        except Exception:
            logger.warning("Failed to refresh Instagram session on startup.")
    else:
        logger.warning("IG_LOGIN_USERNAME/PASSWORD not set; skipping session refresh.")

    asyncio.create_task(cleanup_images_forever())
    asyncio.create_task(run_daily_snapshot())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
