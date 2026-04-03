import asyncio
import os
from playwright.async_api import async_playwright, Page, BrowserContext, Frame

class BrowserManager:
    def __init__(self, headless=False):
        self.headless = False # Hardcoded to False for real-world visual demo validation
        self.playwright = None
        self.browser = None
        self.context: BrowserContext = None
        self.page: Page = None

    async def start(self):
        if not self.playwright:
            self.playwright = await async_playwright().start()
            
            # --- BRAVE BROWSER INTEGRATION ---
            # Default Windows path for Brave
            brave_path = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
            executable_path = brave_path if os.path.exists(brave_path) else None
            
            if executable_path:
                print(f"[Browser] Detected Brave Browser at: {executable_path}")
            else:
                print("[Browser] Defaulting to Chromium.")

            self.browser = await self.playwright.chromium.launch(
                headless=False,
                executable_path=executable_path,
                args=["--start-maximized"]
            )
            self.context = await self.browser.new_context(
                viewport=None, # Use maximized window
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
        
        if not self.page:
            self.page = await self.context.new_page()
            
        return self.page

    async def navigate(self, url: str) -> Page | None:
        if not self.page:
            await self.start()
            
        try:
            print(f"Navigating to {url}...")
            await self.page.goto(url, wait_until="domcontentloaded", timeout=60000)
            return self.page
        except Exception as e:
            print(f"Failed to load {url}: {e}")
            return None

    async def get_ats_frame(self) -> Page | Frame | None:
        """
        The Greenhouse Strategy:
        Detects if Greenhouse is embedded in an iframe on a custom domain.
        If found, routes all logic to that frame context instead.
        """
        if not self.page:
            return None
            
        for frame in self.page.frames:
            if frame.url and "greenhouse.io" in frame.url.lower():
                print(f"[iFrame Strategy] Greenhouse iframe explicitly detected! Routing logic to -> {frame.url}")
                return frame
        return self.page

    async def get_dom_content(self) -> str:
        """Extracts DOM from the main page or Greenhouse iframe depending on context."""
        target = await self.get_ats_frame()
        if target:
            return await target.content()
        return ""

    async def take_screenshot(self, name: str = "debug_screenshot.png") -> str:
        """Captures a screenshot of the current page for visual reasoning."""
        if not self.page:
            return ""
        
        # Ensure the directory exists
        os.makedirs("output/screenshots", exist_ok=True)
        path = f"output/screenshots/{name}"
        await self.page.screenshot(path=path, full_page=True)
        return path

    async def close(self):
        """Cleanly shut down the browser and playwright instance."""
        print("[Browser] Shutting down gracefully...")
        try:
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
        except Exception:
            # Silent fail if already closed or disconnected
            pass

# Instantiate global context orchestrator targeting visual execution
browser_instance = BrowserManager(headless=False)
