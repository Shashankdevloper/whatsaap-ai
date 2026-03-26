"""
skills/report_skill.py
Daily & weekly performance reports.
Auto-triggers at REPORT_TIME (default 21:00) via background thread.
Reports saved to C:\prosnal\memory\reports\
"""
import os
import json
import time
import threading
from collections import Counter
from datetime import datetime, timedelta
from typing import List, Dict, Any, Callable
from core.skill import Skill
import core.session_memory as sm

MEMORY_DIR  = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory")
REPORTS_DIR = os.path.join(MEMORY_DIR, "reports")


class ReportSkill(Skill):

    def __init__(self):
        self._speak_fn           = None
        self._last_report_date   = None
        self._last_weekly_date   = None
        self._stop_event         = threading.Event()

    @property
    def name(self) -> str:
        return "report_skill"

    def initialize(self, context: dict):
        self._speak_fn = context.get("speak_fn")
        self._stop_event.clear()
        t = threading.Thread(target=self._scheduler_loop, daemon=True)
        t.start()
        print("ReportSkill: Scheduler started.")

    def _scheduler_loop(self):
        while not self._stop_event.is_set():
            try:
                now         = datetime.now()
                report_time = os.environ.get("REPORT_TIME", "21:00")
                h, m        = map(int, report_time.split(":"))

                # Daily report
                if (now.hour == h and now.minute == m
                        and self._last_report_date != now.date()):
                    self._last_report_date = now.date()
                    report = self._build_daily_report()
                    self._save_report(report, "daily")
                    if self._speak_fn:
                        self._speak_fn(report[:400])  # Speak first 400 chars

                # Weekly report (Sunday)
                if (now.weekday() == 6 and now.hour == h and now.minute == m
                        and self._last_weekly_date != now.date()):
                    self._last_weekly_date = now.date()
                    weekly = self._build_weekly_report()
                    self._save_report(weekly, "weekly")

            except Exception as e:
                print(f"[ReportSkill] Scheduler error: {e}")
            time.sleep(60)

    # ------------------------------------------------------------------
    def _build_daily_report(self) -> str:
        sessions = sm.load_recent(n_days=1, max_entries=100)
        total    = len(sessions)
        if total == 0:
            return "Shashank ji, aaj koi kaam nahi hua. Kal zaroor karein!"

        # Count action types
        apps_opened, notes_saved, reminders_set, queries = [], [], [], []
        for s in sessions:
            j = s.get("jarvis", "").lower()
            u = s.get("user", "")
            if "khol rahi hoon" in j or "opening" in j:
                apps_opened.append(u)
            elif "note save" in j:
                notes_saved.append(u)
            elif "reminder set" in j:
                reminders_set.append(u)
            else:
                queries.append(u)

        parts = [f"Shashank ji, aaj ki report! Maine {total} baar aapki madad ki."]
        if apps_opened:
            parts.append(f"{len(apps_opened)} apps khuli.")
        if notes_saved:
            parts.append(f"{len(notes_saved)} notes save hui.")
        if reminders_set:
            parts.append(f"{len(reminders_set)} reminders set hue.")
        parts.append("Bahut achha kaam kiya aaj! Kal bhi aise hi!")
        return " ".join(parts)

    def _build_weekly_report(self) -> str:
        sessions = sm.load_recent(n_days=7, max_entries=500)
        total    = len(sessions)
        if total == 0:
            return "Is hafte koi activity nahi mili."
        daily_counts: dict[str, int] = Counter(s["timestamp"][:10] for s in sessions)
        busiest = max(daily_counts, key=daily_counts.get) if daily_counts else "?"
        return (f"Is hafte ki report: {total} total interactions. "
                f"Sabse busy din: {busiest} ({daily_counts.get(busiest,0)} kaam). "
                f"Agle hafte bhi aise hi achchha kaam karein!")

    def _save_report(self, text: str, kind: str):
        os.makedirs(REPORTS_DIR, exist_ok=True)
        today = datetime.now().strftime("%Y-%m-%d")
        path  = os.path.join(REPORTS_DIR, f"{kind}_report_{today}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text + "\n")

    # ------------------------------------------------------------------
    def daily_report(self) -> str:
        report = self._build_daily_report()
        self._save_report(report, "daily")
        return json.dumps({"status": "success", "report": report})

    def weekly_report(self) -> str:
        report = self._build_weekly_report()
        self._save_report(report, "weekly")
        return json.dumps({"status": "success", "report": report})

    # ------------------------------------------------------------------
    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "daily_report",
                    "description": "Generate today's activity report. 'aaj ki report', 'performance report'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "weekly_report",
                    "description": "Generate this week's activity summary.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {
            "daily_report":  self.daily_report,
            "weekly_report": self.weekly_report,
        }
