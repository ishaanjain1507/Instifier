import httpx, logging, asyncio
from datetime import datetime, timezone
from scraper.constants import API_HEADERS, MAX_POSTS
from scraper.utils import dump

log = logging.getLogger(__name__)
API_URL = "https://i.instagram.com/api/v1/users/web_profile_info/?username={}"

async def fetch_profile(username: str) -> dict | None:
    url = API_URL.format(username)
    async with httpx.AsyncClient(timeout=20) as client:
        try:
            r = await client.get(url, headers=API_HEADERS)
            # If IG returns 401, return None quietly:
            if r.status_code == 401:
                log.debug("API unauthorized for %s, falling back to DOM", username)
                return None

            r.raise_for_status()
            raw = r.json().get("data", {}).get("user", {})
            if not raw:
                return None

            dump(raw, f"api_{username}")
            return _normalise(raw)

        except httpx.HTTPStatusError as e:
            # Any non‑401 HTTP error (e.g. 404/429) gets a warning
            log.warning("API fetch HTTP error for %s: %s", username, e)
            return None
        except Exception:
            # Only log real exceptions
            log.exception("Unexpected error fetching %s via API", username)
            return None

def _normalise(raw: dict) -> dict:
    edges = (raw.get("edge_owner_to_timeline_media") or {}).get("edges", [])[:MAX_POSTS]
    posts = []
    for edge in edges:
        node = edge.get("node")
        if not node:
            continue
        posts.append({
            "id": node["id"],
            "image_url": node["display_url"],
            "is_video": node["is_video"],
            "video_views": node.get("video_view_count", 0),
            "likes": node["edge_liked_by"]["count"],
            "comments": node["edge_media_to_comment"]["count"],
            "timestamp": node["taken_at_timestamp"],
            "caption": (node["edge_media_to_caption"]["edges"] or [{}])[0]
                       .get("node", {}).get("text", ""),
        })

    followers = raw["edge_followed_by"]["count"]
    total_eng = sum(p["likes"] + p["comments"] + p["video_views"] for p in posts)

    return {
        "username": raw["username"],
        "name": raw.get("full_name", ""),
        "account_type": (
            "Business" if raw.get("is_business_account")
            else "Creator" if raw.get("is_professional_account")
            else "Personal"
        ),
        "profile_url": f"https://www.instagram.com/{raw['username']}/",
        "follower_count": followers,
        "following_count": raw["edge_follow"]["count"],
        "bio": raw.get("biography", ""),
        "number_of_posts": raw.get("edge_owner_to_timeline_media", {}).get("count", 0),
        "posts": posts,
        "engagement_rate": round((total_eng / followers) * 100, 2) if followers else 0,
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "source": "api",
    }
