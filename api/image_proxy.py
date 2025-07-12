import os
import httpx
import aiofiles
import asyncio
from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import FileResponse

router = APIRouter(tags=["Images"])

TEMP_DIR = "static/temp_images"
os.makedirs(TEMP_DIR, exist_ok=True)

@router.get("/image-cache")
async def fetch_and_cache_image(
    url: str = Query(...),
    creator_id: str = Query(...)
):
    """Downloads and caches the profile picture using creator_id."""
    image_path = os.path.join(TEMP_DIR, f"{creator_id}.jpg")

    if os.path.exists(image_path):
        return FileResponse(image_path, media_type="image/jpeg")

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(url)
            response.raise_for_status()

        async with aiofiles.open(image_path, "wb") as f:
            await f.write(response.content)

        return FileResponse(image_path, media_type="image/jpeg")

    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Failed to fetch image: {e}")


# 🧹 Periodic cleanup job
async def cleanup_images_forever():
    while True:
        for filename in os.listdir(TEMP_DIR):
            path = os.path.join(TEMP_DIR, filename)
            try:
                if os.path.isfile(path):
                    os.remove(path)
            except Exception:
                pass
        await asyncio.sleep(600)  # 10 minutes


def start_cleanup_task(app):
    loop = asyncio.get_event_loop()
    loop.create_task(cleanup_images_forever())
