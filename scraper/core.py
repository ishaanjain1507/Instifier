# scraper/core.py
import logging, asyncio
from datetime import datetime, timezone
from scraper.api_client import fetch_profile as fetch_api
from scraper.dom.browser import browser_ctx
from scraper.dom.header import extract_header
from scraper.dom.posts import extract_posts

log = logging.getLogger(__name__)

class InstagramScraper:
    async def scrape_profile(self, username: str) -> dict | None:
        # 1) Try private API
        data = await fetch_api(username)
        if data:
            return data

        # 2) Fallback to DOM
        async with browser_ctx() as ctx:
            page = await ctx.new_page()
            head = await extract_header(page, username)
            if not head:
                return None

            posts = await extract_posts(page)
            head["posts"] = posts
            head["scraped_at"] = datetime.now(timezone.utc).isoformat()
            head["source"] = "dom"
            return head

# Shared instance
_scraper = InstagramScraper()

async def scrape_profile(username: str):
    return await _scraper.scrape_profile(username)
