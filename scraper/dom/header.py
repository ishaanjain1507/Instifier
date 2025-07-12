# scraper/dom/header.py
import logging
from scraper.utils import iso, num
from scraper.constants import MAX_POSTS

log = logging.getLogger(__name__)

async def extract_header(page, username: str) -> dict | None:
    await page.goto(f"https://www.instagram.com/{username}/", timeout=30_000)
    await page.wait_for_selector("header", timeout=15_000)

    data = {"username": username, "profile_url": page.url}

    # name
    try:
        data["name"] = (await page.locator("header h1, header h2").first.text_content()) or ""
    except Exception:
        data["name"] = ""

    # stats
    stats = await page.locator("header ul li").all()
    for li in stats:
        t = (await li.text_content() or "").lower()
        if "followers" in t:
            data["follower_count"] = num(t)
        elif "following" in t:
            data["following_count"] = num(t)
        elif "posts" in t:
            data["number_of_posts"] = num(t)

    # bio
    spans = await page.locator("header section div span").all()
    texts = []
    for span in spans:
        txt = await span.text_content()
        if txt:
            texts.append(txt.strip())
    data["bio"] = "\n".join(texts).strip()


    return data
