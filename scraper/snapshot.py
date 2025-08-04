# scraper/snapshot.py

import asyncio
from datetime import datetime, timezone
from database.mongo import snapshots_collection, creators_collection
from scraper.core import scrape_profile

async def snapshot_creator(username: str):
    data = await scrape_profile(username)
    if not data:
        return

    now = datetime.now(timezone.utc)
    posts = []
    for p in data.get("posts", []):
        posts.append({
            "post_id":    p["id"],
            "post_type":  "reel" if p.get("is_video") else "post",
            "likes":      p.get("likes", 0),
            "comments":   p.get("comments", 0),
            "views":      p.get("video_views", 0),
        })

    await snapshots_collection.insert_one({
        "username":       username,
        "snapshot_time":  now.isoformat(),
        "follower_count": data.get("follower_count", 0),
        "posts":          posts,
    })

async def run_minute_snapshots(interval_seconds: int = 600):
    # fetch all usernames once
    cursor = creators_collection.find({}, {"username": 1})
    usernames = [d["username"] async for d in cursor]

    while True:
        await asyncio.gather(*(snapshot_creator(u) for u in usernames))
        await asyncio.sleep(interval_seconds)
