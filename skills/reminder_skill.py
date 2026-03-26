"""
skills/reminder_skill.py
Reminder system with background thread, natural Hindi/English time parsing.
Saves to C:\prosnal\memory\reminders.json
"""
import os
import json
import uuid
import time
import threading
import re
from datetime import datetime, timedelta
from typing import List, Dict, Any, Callable
from core.skill import Skill

MEMORY_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory")
REMINDERS_FILE = os.path.join(MEMORY_DIR, "reminders.json")


def _load_reminders() -> list:
    os.makedirs(MEMORY_DIR, exist_ok=True)
    if os.path.exists(REMINDERS_FILE):
        try:
            with open(REMINDERS_FILE, encoding="utf-8") as f:
                return json.load(f).get("reminders", [])
        except Exception:
            pass
    return []


def _save_reminders(reminders: list):
    os.makedirs(MEMORY_DIR, exist_ok=True)
    with open(REMINDERS_FILE, "w", encoding="utf-8") as f:
        json.dump({"reminders": reminders}, f, indent=2, ensure_ascii=False)


def _parse_time(time_str: str, is_tomorrow: bool = False) -> datetime | None:
    """
    Parse natural time expressions.
    Examples: "5 baje", "17:00", "9:30", "3:45 baje"
    Returns datetime for today (or tomorrow if is_tomorrow=True).
    """
    time_str = time_str.strip().lower()
    now = datetime.now()
    base = now + timedelta(days=1) if is_tomorrow else now

    # Match "HH:MM" or "H:MM"
    m = re.match(r"(\d{1,2}):(\d{2})", time_str)
    if m:
        h, mn = int(m.group(1)), int(m.group(2))
        return base.replace(hour=h, minute=mn, second=0, microsecond=0)

    # Match single number (hour) with optional "baje"
    m = re.match(r"(\d{1,2})\s*(?:baje|bajey|:00)?", time_str)
    if m:
        h = int(m.group(1))
        # Heuristic: if hour <= 6, assume PM (17–18–19 etc.)
        # unless "subah" / "morning" in context (handled by caller)
        if h <= 6:
            h += 12
        return base.replace(hour=h, minute=0, second=0, microsecond=0)

    return None


class ReminderSkill(Skill):

    def __init__(self):
        self._speak_fn = None          # injected in initialize()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def name(self) -> str:
        return "reminder_skill"

    def initialize(self, context: dict):
        """Start background reminder checker thread."""
        # Try to get speak function from context or import lazily
        self._speak_fn = context.get("speak_fn")
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._checker_loop, daemon=True)
        self._thread.start()
        print("ReminderSkill: Background checker started.")

    def _checker_loop(self):
        """Check every 30 seconds for due reminders."""
        while not self._stop_event.is_set():
            try:
                self._check_due()
            except Exception as e:
                print(f"[ReminderSkill] Checker error: {e}")
            time.sleep(30)

    def _check_due(self):
        reminders = _load_reminders()
        now = datetime.now()
        changed = False
        for r in reminders:
            if r.get("done"):
                continue
            try:
                dt = datetime.strptime(r["datetime"], "%Y-%m-%d %H:%M")
                alert_dt = dt - timedelta(minutes=int(r.get("alert_before_mins", 2)))
                if now >= alert_dt:
                    msg = f"Shashank ji, {r['message']}!"
                    if now < dt:
                        mins_left = int((dt - now).total_seconds() // 60)
                        msg = f"Shashank ji, {mins_left} minute mein {r['message']}!"
                    print(f"[ReminderSkill] ALERT: {msg}")
                    self._speak(msg)
                    r["done"] = True
                    changed = True
            except Exception as e:
                print(f"[ReminderSkill] Parse error for {r}: {e}")
        if changed:
            _save_reminders(reminders)

    def _speak(self, text: str):
        if self._speak_fn:
            self._speak_fn(text)
        else:
            try:
                from core.voice import speak
                speak(text)
            except Exception:
                print(f"Khushi: {text}")

    # ------------------------------------------------------------------
    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "add_reminder",
                    "description": "Save a reminder. Use when user says 'yaad dilana', 'reminder set karo', etc.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "message":           {"type": "string",  "description": "What to remind about"},
                            "datetime_str":      {"type": "string",  "description": "Date-time string YYYY-MM-DD HH:MM"},
                            "alert_before_mins": {"type": "integer", "description": "Alert N minutes before (default 2)"}
                        },
                        "required": ["message", "datetime_str"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "list_today_reminders",
                    "description": "List all reminders for today.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "delete_reminder",
                    "description": "Delete a reminder by keyword match.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "keyword": {"type": "string", "description": "Keyword to match in reminder message"}
                        },
                        "required": ["keyword"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "parse_and_add_reminder",
                    "description": "Parse a natural language reminder command and save it. "
                                   "e.g. '5 baje meeting yaad dilana', 'kal 9 baje doctor'",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "raw_text": {"type": "string", "description": "The full natural language reminder command"}
                        },
                        "required": ["raw_text"]
                    }
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {
            "add_reminder":          self.add_reminder,
            "list_today_reminders":  self.list_today_reminders,
            "delete_reminder":       self.delete_reminder,
            "parse_and_add_reminder": self.parse_and_add_reminder,
        }

    # ------------------------------------------------------------------
    def add_reminder(self, message: str, datetime_str: str, alert_before_mins: int = 2) -> str:
        try:
            # Validate / normalise format
            dt = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M")
            reminders = _load_reminders()
            entry = {
                "id":                str(uuid.uuid4())[:8],
                "message":           message,
                "datetime":          dt.strftime("%Y-%m-%d %H:%M"),
                "alert_before_mins": int(alert_before_mins),
                "done":              False,
                "created":           datetime.now().strftime("%Y-%m-%d %H:%M"),
            }
            reminders.append(entry)
            _save_reminders(reminders)
            return json.dumps({"status": "success",
                                "message": f"Reminder set: '{message}' at {dt.strftime('%d %b %H:%M')}"})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def parse_and_add_reminder(self, raw_text: str) -> str:
        """Parse Hindi/English natural language and save reminder."""
        text = raw_text.lower().strip()
        now  = datetime.now()

        is_tomorrow = "kal" in text
        is_morning  = any(w in text for w in ["subah", "morning", "am"])
        is_evening  = any(w in text for w in ["shaam", "evening", "pm", "raat"])

        # Extract hour from patterns like "5 baje", "17:30", "9:00 baje"
        time_match = re.search(r"(\d{1,2}(?::\d{2})?)\s*(?:baje|bajey|:00|am|pm)?", text)
        if not time_match:
            return json.dumps({"status": "error", "message": "Samajh nahi aaya time. Please specify e.g. '5 baje' or '17:00'."})

        time_part = time_match.group(1)
        # Parse hour/minute
        if ":" in time_part:
            h, mn = map(int, time_part.split(":"))
        else:
            h, mn = int(time_part), 0

        # AM/PM / morning/evening heuristics
        if is_morning and h > 12:
            h -= 12
        elif is_evening and h < 12:
            h += 12
        elif not is_morning and not is_evening and h <= 6:
            h += 12  # default: 5 baje = 17:00

        base = now + timedelta(days=1) if is_tomorrow else now
        dt = base.replace(hour=h, minute=mn, second=0, microsecond=0)

        # If the computed time is already past today, move to tomorrow
        if dt < now and not is_tomorrow:
            dt += timedelta(days=1)

        # Extract message: everything that's not the time or trigger words
        msg = re.sub(r"\b(?:kal|aaj|subah|shaam|raat|baje|bajey|yaad\s+dilana|reminder|set\s+karo)\b", "", text)
        msg = re.sub(r"\b\d{1,2}(?::\d{2})?\b", "", msg).strip(" -,.")
        if not msg:
            msg = raw_text  # fallback to full text

        return self.add_reminder(
            message           = msg,
            datetime_str      = dt.strftime("%Y-%m-%d %H:%M"),
            alert_before_mins = 2,
        )

    def list_today_reminders(self) -> str:
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            reminders = [r for r in _load_reminders()
                         if r["datetime"].startswith(today) and not r.get("done")]
            if not reminders:
                return json.dumps({"status": "success", "message": "Aaj koi reminder nahi hai."})
            lines = [f"• {r['datetime'][11:]} – {r['message']}" for r in reminders]
            return json.dumps({"status": "success",
                                "reminders": reminders,
                                "summary": "Aaj ke reminders:\n" + "\n".join(lines)})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def delete_reminder(self, keyword: str) -> str:
        try:
            kw = keyword.lower()
            reminders = _load_reminders()
            before = len(reminders)
            reminders = [r for r in reminders if kw not in r["message"].lower()]
            _save_reminders(reminders)
            removed = before - len(reminders)
            if removed:
                return json.dumps({"status": "success",
                                    "message": f"{removed} reminder(s) '{keyword}' hata diya."})
            return json.dumps({"status": "not_found",
                                "message": f"'{keyword}' naam ka koi reminder nahi mila."})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})
