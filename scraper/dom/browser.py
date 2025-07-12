# scraper/dom/browser.py
from contextlib import asynccontextmanager
from playwright.async_api import async_playwright

@asynccontextmanager
async def browser_ctx():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        try:
            ctx = await browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/122.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1366, "height": 768},
            )
            yield ctx
        finally:
            await browser.close()
