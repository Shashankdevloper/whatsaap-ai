"""
skills/briefing_skill.py
Daily morning briefing: greeting + weather + reminders + news + quote.
Auto-triggers at BRIEFING_TIME (default 08:00) via background thread.
"""
import os
import json
import time
import random
import threading
import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import List, Dict, Any, Callable
from core.skill import Skill

HINDI_QUOTES = [
    "Karm karo, phal ki chinta mat karo. — Bhagavad Gita",
    "Jo hota hai, achhe ke liye hota hai.",
    "Mushkilein insaan ko mazboot banati hain.",
    "Haar mat maano, jeet tumhari hai.",
    "Sapne woh nahi jo sone mein aate hain, sapne woh hain jo sone nahi dete. — A.P.J. Abdul Kalam",
    "Safalta ka koi shortcut nahi hota.",
    "Zindagi chhoti hai, ise khushi se jiyo.",
    "Mehnat ka phal meetha hota hai.",
    "Kal kya hoga koi nahi jaanta, aaj ko best banao.",
    "Confidence hi sabse bada hathiyar hai.",
    "Har din ek nayi shuruaat hai.",
    "Gir ke uthna hi asli jeet hai.",
    "Aaj ka kaam aaj hi karo.",
    "Zindagi mein positivity rakho.",
    "Choti choti khushiyon mein badi khushi dhundo.",
    "Mehnat, lagan aur sabr — yahi hai safalta ki kunji.",
    "Apne aap par bharosa rakho.",
    "Doosron ki madad karo, khushi milegi.",
    "Seekhna kabhi band mat karo.",
    "Har pareshani ka hal hota hai — darо mat.",
]

HINDI_DAYS = ["Somvar", "Mangalvar", "Budhvar", "Guruvar", "Shukrawar", "Shanivaar", "Ravivaar"]


class BriefingSkill(Skill):

    def __init__(self):
        self._speak_fn          = None
        self._last_briefing_date = None
        self._stop_event        = threading.Event()

    @property
    def name(self) -> str:
        return "briefing_skill"

    def initialize(self, context: dict):
        self._speak_fn = context.get("speak_fn")
        self._stop_event.clear()
        t = threading.Thread(target=self._scheduler_loop, daemon=True)
        t.start()
        print("BriefingSkill: Scheduler started.")

    def _scheduler_loop(self):
        """Check every 60 seconds; trigger briefing at BRIEFING_TIME once per day."""
        while not self._stop_event.is_set():
            try:
                now   = datetime.now()
                btime = os.environ.get("BRIEFING_TIME", "08:00")
                h, m  = map(int, btime.split(":"))
                if (now.hour == h and now.minute == m
                        and self._last_briefing_date != now.date()):
                    self._last_briefing_date = now.date()
                    briefing = self._build_briefing()
                    if self._speak_fn:
                        self._speak_fn(briefing)
            except Exception as e:
                print(f"[BriefingSkill] Scheduler error: {e}")
            time.sleep(60)

    # ------------------------------------------------------------------
    def _build_briefing(self) -> str:
        parts = []
        now   = datetime.now()

        # 1. Greeting
        day      = HINDI_DAYS[now.weekday()]
        date_str = now.strftime("%d %B %Y")
        hour     = now.hour
        if   hour < 12: greeting = "Good morning"
        elif hour < 17: greeting = "Good afternoon"
        else:           greeting = "Good evening"
        parts.append(f"Shashank ji, {greeting}! Aaj {day} hai, {date_str}.")

        # 2. Weather
        w = self._get_weather()
        if w:
            parts.append(w)

        # 3. Reminders
        r = self._get_reminders_text()
        if r:
            parts.append(r)

        # 4. News
        n = self._get_news()
        if n:
            parts.append(n)

        # 5. Quote
        parts.append(f"Aaj ka vichar: {random.choice(HINDI_QUOTES)}")

        return "  ".join(parts)

    def _get_weather(self) -> str:
        try:
            key  = os.environ.get("OPENWEATHERMAP_API_KEY", "")
            city = os.environ.get("DEFAULT_CITY", "Lucknow")
            if not key or "your_" in key:
                return f"{city} ka mausam: API key .env mein set karo."
            url = (f"http://api.openweathermap.org/data/2.5/weather"
                   f"?q={city}&appid={key}&units=metric&lang=en")
            r = requests.get(url, timeout=6)
            d = r.json()
            desc = d["weather"][0]["description"]
            temp = d["main"]["temp"]
            feel = d["main"]["feels_like"]
            return (f"{city} mein aaj {desc} hai, "
                    f"temperature {temp:.0f}°C, feel {feel:.0f}°C.")
        except Exception as e:
            print(f"[BriefingSkill] Weather error: {e}")
            return ""

    def _get_reminders_text(self) -> str:
        try:
            from skills.reminder_skill import _load_reminders
            today     = datetime.now().strftime("%Y-%m-%d")
            reminders = [r for r in _load_reminders()
                         if r["datetime"].startswith(today) and not r.get("done")]
            if not reminders:
                return "Aaj koi reminder nahi hai."
            lines = [f"{r['datetime'][11:]} pe {r['message']}" for r in reminders]
            return f"Aaj ke {len(reminders)} reminders: " + ", aur ".join(lines) + "."
        except Exception as e:
            print(f"[BriefingSkill] Reminders error: {e}")
            return ""

    def _get_news(self) -> str:
        try:
            url = ("https://news.google.com/rss/search"
                   "?q=India+top+news+today&hl=en-IN&gl=IN&ceid=IN:en")
            r = requests.get(url, timeout=8,
                             headers={"User-Agent": "Mozilla/5.0"})
            root = ET.fromstring(r.content)
            headlines = []
            for item in root.iter("item"):
                title = item.find("title")
                if title is not None and title.text:
                    t = title.text.split(" - ")[0].strip()
                    headlines.append(t)
                if len(headlines) >= 3:
                    break
            if headlines:
                return ("Aaj ki top khabrein: "
                        + ".  ".join(f"{i+1}: {h}" for i, h in enumerate(headlines)) + ".")
            return ""
        except Exception as e:
            print(f"[BriefingSkill] News error: {e}")
            return ""

    # ------------------------------------------------------------------
    def morning_briefing(self) -> str:
        """Called on-demand ('good morning Khushi' / 'aaj ka briefing do')."""
        return json.dumps({
            "status":  "success",
            "briefing": self._build_briefing()
        })

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "morning_briefing",
                    "description": ("Give the full morning briefing: greeting, weather, "
                                    "reminders, news, and quote. "
                                    "Use for 'good morning', 'aaj ka briefing do'."),
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {"morning_briefing": self.morning_briefing}
