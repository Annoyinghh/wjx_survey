"""
Browser Context Pool Manager
One browser process, multiple lightweight contexts (~15-30MB each)
"""
import asyncio
import threading
import time
import logging
from playwright.async_api import async_playwright, Browser, BrowserContext

logger = logging.getLogger(__name__)


class BrowserPool:
    def __init__(self, max_contexts=20, headless=True, proxy=None):
        self.max_contexts = max_contexts
        self.headless = headless
        self.proxy = proxy
        self._playwright = None
        self._browser = None
        self._lock = asyncio.Lock()
        self._semaphore = None
        self._contexts_in_use = set()
        self._loop = None
        self._thread = None
        self._ready = threading.Event()

    def start(self):
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        self._ready.wait(timeout=30)
        if not self._ready.is_set():
            raise RuntimeError("Browser pool failed to start")

    def _run_loop(self):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._semaphore = asyncio.Semaphore(self.max_contexts)
        self._loop.run_until_complete(self._init_browser())
        self._ready.set()
        self._loop.run_forever()

    async def _init_browser(self):
        self._playwright = await async_playwright().start()
        launch_args = {
            "headless": self.headless,
            "args": [
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--disable-blink-features=AutomationControlled",
            ]
        }
        if self.proxy:
            launch_args["proxy"] = {"server": self.proxy}
        self._browser = await self._playwright.chromium.launch(**launch_args)
        logger.info("Browser launched, pool ready (max_contexts=%d)", self.max_contexts)

    def get_context(self, proxy=None):
        future = asyncio.run_coroutine_threadsafe(
            self._get_context(proxy), self._loop
        )
        return future.result(timeout=60)

    async def _get_context(self, proxy=None):
        await self._semaphore.acquire()
        ctx_args = {
            "viewport": {"width": 1920, "height": 1080},
            "user_agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        }
        if proxy:
            ctx_args["proxy"] = {"server": proxy}
        context = await self._browser.new_context(**ctx_args)
        self._contexts_in_use.add(context)
        logger.debug("Context allocated, in_use=%d", len(self._contexts_in_use))
        return context

    def release_context(self, context):
        asyncio.run_coroutine_threadsafe(
            self._release_context(context), self._loop
        )

    async def _release_context(self, context):
        try:
            await context.close()
        except Exception:
            pass
        self._contexts_in_use.discard(context)
        self._semaphore.release()
        logger.debug("Context released, in_use=%d", len(self._contexts_in_use))

    async def _shutdown(self):
        for ctx in list(self._contexts_in_use):
            try:
                await ctx.close()
            except Exception:
                pass
        self._contexts_in_use.clear()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        logger.info("Browser pool shut down")

    def shutdown(self):
        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(self._shutdown(), self._loop)
            self._loop.call_soon_threadsafe(self._loop.stop)

    @property
    def in_use_count(self):
        return len(self._contexts_in_use)

    def __del__(self):
        self.shutdown()
