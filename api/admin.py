from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query
from fastapi.responses import FileResponse
from typing import List
from database.mongo import creators_collection, orders_collection, users_collection
from auth.dependencies import get_current_user
from bson import ObjectId
import pandas as pd
from io import BytesIO
import traceback
import asyncio
import re
from datetime import datetime, timezone
import logging
import requests
import os
from hashlib import sha256
from scraper import scrape_profile

router = APIRouter(tags=["Admin"])
logger = logging.getLogger(__name__)

# Temporary images directory
temp_dir = "static/temp_images"
os.makedirs(temp_dir, exist_ok=True)

async def get_current_admin(user_email: str = Depends(get_current_user)):
    user = await users_collection.find_one({"email": user_email})
    if not user or not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user_email

# === Parse Followers Text ===
def parse_count(val):
    if pd.isna(val):
        return 0
    val = str(val).lower().strip()
    val = val.replace(",", "").replace("~", "").replace("—", "-").replace("–", "-")
    if "-" in val:
        parts = val.split("-")
        try:
            nums = [float(p) for p in parts if p]
            return int(sum(nums) / len(nums))
        except:
            return 0
    match = re.match(r"([\d.]+)\s*([kmb]?)", val)
    if match:
        number, suffix = match.groups()
        mults = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000}
        return int(float(number) * mults.get(suffix, 1))
    try:
        return int(float(val))
    except:
        return 0

# === List all creators ===
@router.get("/creators", response_model=List[dict])
async def admin_list_creators(admin: str = Depends(get_current_admin)):
    try:
        cursor = creators_collection.find({})
        docs = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            docs.append(doc)
        return docs
    except Exception:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Error fetching creators")

# === Update creator metadata ===
@router.put("/creators/{creator_id}")
async def admin_update_creator(
    creator_id: str,
    data: dict,
    admin: str = Depends(get_current_admin)
):
    try:
        result = await creators_collection.update_one(
            {"_id": ObjectId(creator_id)},
            {"$set": data}
        )
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Creator not found")
        return {"status": "updated"}
    except HTTPException:
        raise
    except Exception:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Error updating creator")

# === Upload Excel and Scrape All ===
@router.post("/creators/upload-excel")
async def upload_excel(
    file: UploadFile = File(...),
    admin: str = Depends(get_current_admin)
):
    import time
    start_time = time.time()
    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="Only Excel files are supported.")
    content = await file.read()
    df = pd.read_excel(BytesIO(content), engine='openpyxl')
    df.columns = [c.strip().lower() for c in df.columns]
    required_columns = [
        "username", "profile_link", "followers", "insights",
        "avg reel views", "avg story views",
        "price for reel+ story (inr)", "price of 2 story"
    ]
    for col in required_columns:
        if col not in df.columns:
            raise HTTPException(status_code=400, detail=f"Missing required column: {col}")
    inserted, failed = [], []
    tasks = []
    for _, row in df.iterrows():
        uname = str(row["username"]).strip().lower()
        existing = await creators_collection.find_one({"username": uname}, {"scraped_at": 1})
        if existing:
            try:
                last = datetime.fromisoformat(existing["scraped_at"])
                if (datetime.now(timezone.utc)-last).days<1:
                    continue
            except: pass
        tasks.append((uname,row))
    async def process(uname, row):
        try:
            scraped = await scrape_profile(uname)
            if not scraped: return (uname,False)
            scraped.update({
                "profile_url": row["profile_link"],
                "follower_count": parse_count(row["followers"]),
                "insights": row["insights"],
                "avg_reel_views": parse_count(row["avg reel views"]),
                "avg_story_views": parse_count(row["avg story views"]),
                "price_reel_story": parse_count(row["price for reel+ story (inr)"]),
                "price_2_story": parse_count(row["price of 2 story"]),
                "source": "excel+scraped",
                "scraped_at": datetime.now(timezone.utc).isoformat()
            })
            await creators_collection.update_one({"username":uname},{"$set":scraped},upsert=True)
            return (uname,True)
        except:
            return (uname,False)
    results = await asyncio.gather(*[process(u,r) for u,r in tasks])
    for u,ok in results:
        (inserted if ok else failed).append(u)
    return {"message":f"{len(inserted)} inserted", "inserted":inserted, "failed":failed, "total_time_seconds":round(time.time()-start_time,2)}

# === View all orders ===
@router.get("/orders", response_model=List[dict])
async def admin_list_orders(admin: str = Depends(get_current_admin)):
    try:
        cursor = orders_collection.find({})
        orders=[]
        async for o in cursor:
            o["_id"] = str(o["_id"])
            orders.append(o)
        return orders
    except Exception:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Error fetching orders")

# === Image proxy ===
@router.get("/image-cache")
def image_cache(url: str = Query(...)):
    # hash URL to filename
    fname = sha256(url.encode()).hexdigest() + ".jpg"
    fpath = os.path.join(temp_dir, fname)
    if not os.path.exists(fpath):
        headers={"User-Agent":"Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code!=200:
            raise HTTPException(400,"Failed to download image")
        with open(fpath,"wb") as f:
            f.write(resp.content)
    return FileResponse(fpath, media_type="image/jpeg")
