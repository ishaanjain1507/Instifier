# services/weekly_metrics.py
from datetime import date, timedelta
from database.mongo import metrics_collection

async def get_weekly_deltas(username: str) -> dict:
    today   = date.today().isoformat()
    pastday = (date.today() - timedelta(days=7)).isoformat()

    snaps = {
        d["snapshot_date"]: d
        async for d in metrics_collection.find(
            {"username": username, "snapshot_date": {"$in": [today, pastday]}},
            {"_id": 0},
        )
    }
    if today not in snaps or pastday not in snaps:
        return {}  # not enough data yet

    now_posts  = {p["post_id"]: p for p in snaps[today]["posts"]}
    old_posts  = {p["post_id"]: p for p in snaps[pastday]["posts"]}

    likes  = sum(now_posts[k]["likes"]    - old_posts.get(k, {}).get("likes", 0)    for k in now_posts)
    cmts   = sum(now_posts[k]["comments"] - old_posts.get(k, {}).get("comments", 0) for k in now_posts)
    views  = sum(now_posts[k]["views"]    - old_posts.get(k, {}).get("views", 0)    for k in now_posts)

    followers = snaps[today]["follower_count"]
    er = round((likes + cmts + views) / followers * 100, 2) if followers else 0

    return {
        "total_likes":    likes,
        "total_comments": cmts,
        "total_views":    views,
        "engagement_rate": er,
    }
