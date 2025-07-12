# scraper/dom/posts.py
import logging, asyncio
from scraper.constants import MAX_POSTS, POST_TIMEOUT_MS
from scraper.utils import num, iso

log = logging.getLogger(__name__)

async def extract_posts(page, *, limit=MAX_POSTS):
    posts = []
    anchors = await page.locator("article a[role='link']").all()
    for a in anchors[:limit]:
        try:
            await a.click(force=True)
            await page.wait_for_selector('div[role="dialog"]', timeout=POST_TIMEOUT_MS)
            posts.append(await _extract_current_post(page))
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(300)
        except Exception:
            log.exception("Post extract failed")
            continue
    return posts

async def _extract_current_post(page):
    is_video = await page.locator("video").count() > 0
    media_url = (
        await page.locator("video source").first.get_attribute("src")
        if is_video
        else await page.locator("div img").first.get_attribute("src")
    )
    likes = num((await page.locator("section span").first.text_content()) or "0")
    comments = max(await page.locator("ul li").count() - 1, 0)
    ts = await page.locator("time").first.get_attribute("datetime") or ""
    caption = (await page.locator("div span").first.text_content()) or ""
    return {
        "image_url": media_url,
        "is_video": is_video,
        "likes": likes,
        "comments": comments,
        "timestamp": iso(ts),
        "caption": caption,
    }

