# scraper/api_client.py
import asyncio
from datetime import datetime, timezone
import logging

import httpx

from scraper.constants import API_HEADERS, MAX_POSTS
from scraper.utils import dump

log = logging.getLogger(__name__)

API_URL = (
    "https://i.instagram.com/api/v1/users/web_profile_info/?username={}"
)


async def fetch_profile(username: str) -> dict | None:
    """
    Hit Instagram’s internal JSON endpoint.
    Return a normalised dict or None on error/401.
    """
    url = API_URL.format(username)
    async with httpx.AsyncClient(timeout=20) as client:
        try:
            r = await client.get(url, headers=API_HEADERS)
            if r.status_code == 401:
                log.debug("API unauthorised for %s – falling back to DOM", username)
                return None

            r.raise_for_status()
            raw_user = r.json().get("data", {}).get("user", {})
            if not raw_user:
                return None

            dump(raw_user, f"api_{username}")
            return _normalise(raw_user)

        except httpx.HTTPStatusError as exc:
            log.warning("API HTTP error for %s: %s", username, exc)
            return None
        except Exception:
            log.exception("Unexpected error fetching %s via API", username)
            return None


# ─────────────────────────────────────────────────────────────
# helpers
# ─────────────────────────────────────────────────────────────
def _normalise(raw: dict) -> dict:
    """
    Convert Instagram’s user JSON into our mongo document layout.
    """
    raw_posts = []
    edges = (raw.get("edge_owner_to_timeline_media", {}) or {}).get("edges", [])
    for n in edges[:MAX_POSTS]:
        node = n["node"]
        raw_posts.append(
            {
                "id": node["id"],
                "image_url": node["display_url"],
                "is_video": node["is_video"],
                "video_views": node.get("video_view_count", 0),
                "likes": node["edge_liked_by"]["count"],
                "comments": node["edge_media_to_comment"]["count"],
                "timestamp": node["taken_at_timestamp"],
                "caption": (node["edge_media_to_caption"]["edges"] or [{}])[0]
                .get("node", {})
                .get("text", ""),
            }
        )

    followers = raw["edge_followed_by"]["count"]
    total_eng = sum(p["likes"] + p["comments"] + p["video_views"] for p in raw_posts)

    return {
        "username": raw["username"],
        "name": raw.get("full_name", ""),
        # profile picture (HD if present, else regular, else empty string)
        "profile_pic_url": raw.get("profile_pic_url_hd")
        or raw.get("profile_pic_url")
        or "",
        "account_type": (
            "Business"
            if raw.get("is_business_account")
            else "Creator"
            if raw.get("is_professional_account")
            else "Personal"
        ),
        "profile_url": f"https://www.instagram.com/{raw['username']}/",
        "follower_count": followers,
        "following_count": raw["edge_follow"]["count"],
        "bio": raw.get("biography", ""),
        "number_of_posts": raw["edge_owner_to_timeline_media"]["count"],
        "posts": raw_posts,
        "engagement_rate": round((total_eng / followers) * 100, 2) if followers else 0,
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "source": "api",
    }
