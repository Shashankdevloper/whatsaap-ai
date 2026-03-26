"""
skills/youtube_skill.py
YouTube control via Selenium + pyautogui keyboard shortcuts.
"""
import json
import time
import urllib.parse
import pyautogui
from typing import List, Dict, Any, Callable
from core.skill import Skill

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from webdriver_manager.chrome import ChromeDriverManager
    _selenium_ok = True
except ImportError:
    _selenium_ok = False


class YouTubeSkill(Skill):

    def __init__(self):
        self._driver = None

    @property
    def name(self) -> str:
        return "youtube_skill"

    def _get_driver(self):
        """Return existing driver or create a new one."""
        if self._driver:
            try:
                # Quick check if driver is still alive
                _ = self._driver.current_url
                return self._driver
            except Exception:
                self._driver = None

        options = Options()
        options.add_argument("--start-maximized")
        options.add_argument("--disable-notifications")
        options.add_experimental_option("excludeSwitches", ["enable-logging"])
        try:
            service = Service(ChromeDriverManager().install())
            self._driver = webdriver.Chrome(service=service, options=options)
        except Exception:
            # Fallback: assume chromedriver is in PATH
            self._driver = webdriver.Chrome(options=options)
        return self._driver

    # ------------------------------------------------------------------
    def _get_direct_url(self, query: str):
        """
        Use yt-dlp to resolve the first YouTube search result to a direct URL.
        Returns (video_url, title) or (None, None) if yt-dlp unavailable/fails.
        """
        try:
            import yt_dlp
            ydl_opts = {
                "quiet":       True,
                "no_warnings": True,
                "extract_flat": "in_playlist",
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(f"ytsearch1:{query}", download=False)
                if info and info.get("entries"):
                    entry = info["entries"][0]
                    vid_id = entry.get("id") or entry.get("url", "")
                    if vid_id and not vid_id.startswith("http"):
                        vid_url = f"https://www.youtube.com/watch?v={vid_id}"
                    else:
                        vid_url = entry.get("url") or entry.get("webpage_url", "")
                    title = entry.get("title", query)
                    return vid_url, title
        except ImportError:
            print("[YouTube] yt-dlp not installed — run: pip install yt-dlp")
        except Exception as e:
            print(f"[YouTube] yt-dlp lookup failed: {e}")
        return None, None

    def play_youtube(self, query: str) -> str:
        if not _selenium_ok:
            import webbrowser
            webbrowser.open(
                "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
            )
            return json.dumps({"status": "success",
                               "message": f"{query} YouTube pe chala rahi hoon"})
        try:
            # Close any existing driver first
            if self._driver:
                try:
                    self._driver.quit()
                except Exception:
                    pass
                self._driver = None

            options = Options()
            options.add_argument("--start-maximized")
            options.add_argument("--disable-notifications")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_experimental_option("excludeSwitches", ["enable-logging"])
            options.add_experimental_option("detach", True)   # browser stays open

            try:
                service = Service(ChromeDriverManager().install())
                self._driver = webdriver.Chrome(service=service, options=options)
            except Exception:
                self._driver = webdriver.Chrome(options=options)

            search_url = (
                "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
            )
            self._driver.get(search_url)

            # Wait for first video result and click it
            wait = WebDriverWait(self._driver, 10)
            first_video = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "ytd-video-renderer a#video-title"))
            )
            title = first_video.get_attribute("title") or query
            first_video.click()

            print(f"[YouTube] Playing: {title}")
            return json.dumps({"status": "success",
                               "message": f"Chala rahi hoon: {title} 🎵"})

        except Exception as e:
            print(f"[YouTube] Selenium failed: {e} — fallback to webbrowser")
            try:
                import webbrowser
                webbrowser.open(
                    "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
                )
                return json.dumps({"status": "success",
                                   "message": f"{query} YouTube pe chala rahi hoon"})
            except Exception as e2:
                return json.dumps({"status": "error", "message": str(e2)})

    def next_video(self) -> str:
        try:
            if not self._driver:
                return json.dumps({"status": "error",
                                   "message": "YouTube abhi open nahi hai."})
            # Click next video in sidebar (first autoplay/up-next)
            try:
                next_btn = self._driver.find_element(
                    By.CSS_SELECTOR,
                    ".ytp-next-button, a.ytp-next-button"
                )
                next_btn.click()
            except Exception:
                # Fallback: shift+n keyboard shortcut
                self._driver.find_element(By.TAG_NAME, "body").click()
                pyautogui.hotkey("shift", "n")
            return json.dumps({"status": "success", "message": "Agla gaana chal raha hai!"})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def youtube_pause(self) -> str:
        try:
            pyautogui.press("k")
            return json.dumps({"status": "success", "message": "YouTube pause/resume kiya."})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def youtube_fullscreen(self) -> str:
        try:
            pyautogui.press("f")
            return json.dumps({"status": "success", "message": "Full screen mode!"})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def youtube_volume_up(self) -> str:
        try:
            for _ in range(3):
                pyautogui.press("up")
                time.sleep(0.1)
            return json.dumps({"status": "success", "message": "Volume badh gayi!"})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def youtube_volume_down(self) -> str:
        try:
            for _ in range(3):
                pyautogui.press("down")
                time.sleep(0.1)
            return json.dumps({"status": "success", "message": "Volume kam ho gayi!"})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def close_youtube(self) -> str:
        try:
            if self._driver:
                self._driver.quit()
                self._driver = None
            return json.dumps({"status": "success", "message": "YouTube band kar diya."})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    # ------------------------------------------------------------------
    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "play_youtube",
                    "description": "Play a song or video on YouTube. Use for 'youtube pe X bajao', 'X sunao'.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "Song or video to search"}
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "next_video",
                    "description": "Play next video on YouTube. 'agla gaana', 'next song'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "youtube_pause",
                    "description": "Pause or resume YouTube. 'pause karo', 'band karo'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "youtube_fullscreen",
                    "description": "Toggle YouTube fullscreen. 'full screen karo'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "youtube_volume_up",
                    "description": "Increase YouTube volume.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "youtube_volume_down",
                    "description": "Decrease YouTube volume.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "close_youtube",
                    "description": "Close YouTube browser. 'youtube band karo'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {
            "play_youtube":        self.play_youtube,
            "next_video":          self.next_video,
            "youtube_pause":       self.youtube_pause,
            "youtube_fullscreen":  self.youtube_fullscreen,
            "youtube_volume_up":   self.youtube_volume_up,
            "youtube_volume_down": self.youtube_volume_down,
            "close_youtube":       self.close_youtube,
        }
