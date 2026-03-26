"""
skills/focus_skill.py
Focus Mode: blocks distracting websites via hosts file + Pomodoro timer.
Note: hosts file editing requires admin privileges on Windows.
"""
import os
import re
import json
import time
import threading
from datetime import datetime, timedelta
from typing import List, Dict, Any, Callable
from core.skill import Skill

HOSTS_FILE   = r"C:\Windows\System32\drivers\etc\hosts"
MEMORY_DIR   = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory")
HOSTS_BACKUP = os.path.join(MEMORY_DIR, "hosts_backup.txt")
FOCUS_MARKER = "# Khushi Focus Mode Begin"
FOCUS_MARKER_END = "# Khushi Focus Mode End"


class FocusSkill(Skill):

    def __init__(self):
        self._focus_start    = None
        self._pomodoro_work  = 25
        self._pomodoro_break = 5
        self._speak_fn       = None
        self._blocked_sites  = ["youtube.com", "instagram.com", "facebook.com",
                                 "twitter.com", "x.com", "reddit.com"]
        self._pomo_thread    = None
        self._pomo_stop      = threading.Event()

    @property
    def name(self) -> str:
        return "focus_skill"

    def initialize(self, context: dict):
        self._speak_fn = context.get("speak_fn")
        rules = context.get("rules", {})
        self._blocked_sites = rules.get("focus_sites_blocked", self._blocked_sites)

    # ------------------------------------------------------------------
    def toggle_focus(self, on: bool) -> str:
        if on:
            self._focus_start = datetime.now()
            blocked = self._block_sites()
            self._pomo_stop.clear()
            self._pomo_thread = threading.Thread(target=self._pomodoro_loop, daemon=True)
            self._pomo_thread.start()
            msg = (f"Focus mode ON! {self._pomodoro_work} min kaam, phir {self._pomodoro_break} min break. "
                   + (f"Sites blocked: {', '.join(self._blocked_sites[:3])}..." if blocked else
                      "(Admin nahi hai, sites block nahi ho paaye — timer chal raha hai!)"))
            return json.dumps({"status": "success", "message": msg})
        else:
            self._focus_start = None
            self._pomo_stop.set()
            self._unblock_sites()
            return json.dumps({"status": "success",
                               "message": "Focus mode OFF. Break enjoy karo Shashank ji!"})

    def get_focus_time(self) -> str:
        if not self._focus_start:
            return json.dumps({"status": "success",
                               "message": "Focus mode abhi on nahi hai."})
        elapsed = datetime.now() - self._focus_start
        mins  = int(elapsed.total_seconds() // 60)
        secs  = int(elapsed.total_seconds() % 60)
        return json.dumps({"status": "success",
                           "message": f"Focus mode mein {mins} min {secs} sec ho gaye Shashank ji!"})

    # ------------------------------------------------------------------
    def _block_sites(self) -> bool:
        try:
            with open(HOSTS_FILE, "r") as f:
                original = f.read()
            os.makedirs(MEMORY_DIR, exist_ok=True)
            with open(HOSTS_BACKUP, "w") as f:
                f.write(original)
            lines = f"\n{FOCUS_MARKER}\n"
            for site in self._blocked_sites:
                if site not in original:
                    lines += f"127.0.0.1 {site}\n127.0.0.1 www.{site}\n"
            lines += f"{FOCUS_MARKER_END}\n"
            with open(HOSTS_FILE, "a") as f:
                f.write(lines)
            return True
        except PermissionError:
            print("[FocusSkill] Need admin to edit hosts file.")
            return False
        except Exception as e:
            print(f"[FocusSkill] Block error: {e}")
            return False

    def _unblock_sites(self):
        try:
            if os.path.exists(HOSTS_BACKUP):
                with open(HOSTS_BACKUP) as f:
                    content = f.read()
                with open(HOSTS_FILE, "w") as f:
                    f.write(content)
                print("[FocusSkill] Hosts restored.")
            else:
                # Fallback: strip marker block
                with open(HOSTS_FILE, "r") as f:
                    content = f.read()
                cleaned = re.sub(
                    rf"{re.escape(FOCUS_MARKER)}.*?{re.escape(FOCUS_MARKER_END)}\n?",
                    "", content, flags=re.DOTALL
                )
                with open(HOSTS_FILE, "w") as f:
                    f.write(cleaned)
        except PermissionError:
            print("[FocusSkill] Need admin to restore hosts.")
        except Exception as e:
            print(f"[FocusSkill] Unblock error: {e}")

    def _pomodoro_loop(self):
        cycle = 1
        while not self._pomo_stop.is_set() and self._focus_start:
            # Work phase
            for _ in range(self._pomodoro_work * 60):
                if self._pomo_stop.is_set():
                    return
                time.sleep(1)
            if self._pomo_stop.is_set():
                return
            if self._speak_fn:
                self._speak_fn(f"Shashank ji, {self._pomodoro_work} minute ho gaye! "
                               f"Cycle {cycle} khatam — {self._pomodoro_break} min break lo!")
            # Break phase
            for _ in range(self._pomodoro_break * 60):
                if self._pomo_stop.is_set():
                    return
                time.sleep(1)
            if self._pomo_stop.is_set():
                return
            cycle += 1
            if self._speak_fn:
                self._speak_fn(f"Break khatam! Cycle {cycle} shuru — wapas kaam pe!")

    # ------------------------------------------------------------------
    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "toggle_focus",
                    "description": "Enable or disable Focus Mode with Pomodoro timer and website blocking.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "on": {"type": "boolean", "description": "true to enable, false to disable"}
                        },
                        "required": ["on"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_focus_time",
                    "description": "How long focus mode has been active. 'kitna time hua focus mein'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {
            "toggle_focus":   self.toggle_focus,
            "get_focus_time": self.get_focus_time,
        }
