"""
Cron‑friendly helper: take one daily 'all‑time' snapshot
for every creator stored in the DB.  Can be launched:

    python -m scraper.snapshot        # CLI
or driven from FastAPI startup (see main.py patch).
"""
import asyncio, logging
from datetime import date
from database.mongo import creators_collection, metrics_collection
from scraper import scrape_profile

log = logging.getLogger(__name__)

async def snapshot_creator(username: str):
    data = await scrape_profile(username)
    if not data:
        log.warning("snapshot: failed for %s", username)
        return
    doc = {
        "username": username,
        "snapshot_date": date.today().isoformat(),
        "follower_count": data["follower_count"],
        "posts": [
            {
                "post_id": p["id"],
                "likes": p["likes"],
                "comments": p["comments"],
                "views": p.get("video_views", 0),
            }
            for p in data["posts"]
        ],
    }
    await metrics_collection.replace_one(
        {"username": username, "snapshot_date": doc["snapshot_date"]},
        doc,
        upsert=True,
    )

async def run_daily_snapshot():
    usernames = [c["username"] async for c in creators_collection.find({}, {"username": 1})]
    sem = asyncio.Semaphore(25)  # limit concurrency to 25
    async def worker(u):
        async with sem:
            await snapshot_creator(u)
    await asyncio.gather(*(worker(u) for u in usernames))
    log.info("snapshot: completed %d creators", len(usernames))

# CLI support ---------------------------------------------------------------
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_daily_snapshot())
