# scraper/dom/header.py
import logging
from datetime import datetime, timezone
from typing import Dict, Any

from playwright.async_api import Page, TimeoutError as PlaywrightTimeoutError

from scraper.dom.utils import num

logger = logging.getLogger(__name__)


async def extract_header(page: Page, username: str) -> Dict[str, Any]:
    """
    Extract profile‑level data from the header section of an Instagram profile,
    using Playwright. Returns a dict that slots straight into the mongo document.
    """

    data: Dict[str, Any] = {
        "username": username,
        "profile_url": f"https://www.instagram.com/{username}/",
    }

    # Wait for header; abort if we get stuck on login wall
    try:
        await page.wait_for_selector("header", timeout=15_000)
    except PlaywrightTimeoutError:
        logger.error("Header not found for %s – likely hit login page", username)
        raise

    # ── Profile picture ─────────────────────────────────────────────
    img = page.locator("header img")
    profile_pic = ""
    if await img.count():
        profile_pic = await img.first.get_attribute("src") or ""
    data["profile_pic_url"] = profile_pic

    # ── Display name ────────────────────────────────────────────────
    name_node = page.locator("header h1, header h2")
    data["name"] = (
        (await name_node.first.text_content() or "").strip()
        if await name_node.count()
        else ""
    )

    # ── Bio ─────────────────────────────────────────────────────────
    bio_lines = []
    for span in await page.locator("header section div span").all():
        txt = await span.text_content() or ""
        txt = txt.strip()
        if txt:
            bio_lines.append(txt)
    data["bio"] = "\n".join(bio_lines).strip()

    # ── Stats: posts / followers / following ────────────────────────
    stats = {"posts": 0, "followers": 0, "following": 0}
    for li in await page.locator("header ul li").all():
        text = (await li.text_content() or "").lower()
        if "posts" in text:
            stats["posts"] = num(text)
        elif "followers" in text:
            stats["followers"] = num(text)
        elif "following" in text:
            stats["following"] = num(text)

    data["number_of_posts"] = stats["posts"]
    data["follower_count"] = stats["followers"]
    data["following_count"] = stats["following"]

    # account type guess
    if await page.locator("div:has-text('Professional')").count():
        data["account_type"] = "Creator"
    elif await page.locator("div:has-text('Business')").count():
        data["account_type"] = "Business"
    else:
        data["account_type"] = "Personal"

    # placeholder for engagement_rate (filled later after posts scraped)
    data["engagement_rate"] = 0.0
    data["scraped_at"] = datetime.now(timezone.utc).isoformat()
    data["source"] = "dom"

    return data
