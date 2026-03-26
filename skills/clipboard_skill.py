"""
skills/clipboard_skill.py
Background clipboard monitor — saves last 50 items with category tagging.
History saved to C:\prosnal\memory\clipboard_history.json
"""
import os
import re
import json
import time
import threading
from datetime import datetime
from typing import List, Dict, Any, Callable
from core.skill import Skill

try:
    import pyperclip
    _pyperclip_ok = True
except ImportError:
    pyperclip = None
    _pyperclip_ok = False

MEMORY_DIR      = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory")
CLIPBOARD_FILE  = os.path.join(MEMORY_DIR, "clipboard_history.json")
MAX_ITEMS       = 50


def _categorize(text: str) -> str:
    t = text.strip()
    if re.match(r"^\d{10,15}$", t):
        return "phone_number"
    if t.lower().startswith(("http://", "https://")):
        return "link"
    if re.match(r"[^@\s]+@[^@\s]+\.[^@\s]+", t):
        return "email"
    if re.match(r"^[A-Za-z0-9_\-]{24,}$", t) and not " " in t:
        return "api_key"
    if len(t) > 200:
        return "long_text"
    return "text"


class ClipboardSkill(Skill):

    def __init__(self):
        self._last_clip  = ""
        self._stop_event = threading.Event()

    @property
    def name(self) -> str:
        return "clipboard_skill"

    def initialize(self, context: dict):
        rules = context.get("rules", {})
        if rules.get("clipboard_monitor", True) and _pyperclip_ok:
            self._stop_event.clear()
            t = threading.Thread(target=self._monitor_loop, daemon=True)
            t.start()
            print("ClipboardSkill: Monitor started.")
        elif not _pyperclip_ok:
            print("ClipboardSkill: pyperclip not installed — monitor disabled.")

    # ------------------------------------------------------------------
    def _monitor_loop(self):
        while not self._stop_event.is_set():
            try:
                current = pyperclip.paste()
                if current and current.strip() and current != self._last_clip:
                    self._last_clip = current
                    self._save_item(current)
            except Exception:
                pass
            time.sleep(2)

    def _load(self) -> dict:
        os.makedirs(MEMORY_DIR, exist_ok=True)
        if os.path.exists(CLIPBOARD_FILE):
            try:
                with open(CLIPBOARD_FILE, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"items": []}

    def _save_item(self, text: str):
        data  = self._load()
        entry = {
            "content":  text[:500],
            "category": _categorize(text),
            "time":     datetime.now().strftime("%Y-%m-%d %H:%M"),
            "label":    "",
        }
        data["items"].append(entry)
        data["items"] = data["items"][-MAX_ITEMS:]
        try:
            with open(CLIPBOARD_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[ClipboardSkill] Save error: {e}")

    # ------------------------------------------------------------------
    def get_recent_clipboard(self, n: int = 5, category: str = None) -> str:
        data  = self._load()
        items = list(reversed(data.get("items", [])))
        if category:
            items = [i for i in items if i["category"] == category]
        items = items[:int(n)]
        if not items:
            cat_note = f" (category: {category})" if category else ""
            return json.dumps({"status": "success",
                               "message": f"Clipboard history{cat_note} mein kuch nahi hai."})
        lines = [f"• [{i['time'][11:]}] [{i['category']}] {i['content'][:80]}" for i in items]
        return json.dumps({
            "status":  "success",
            "summary": f"Recent clipboard ({len(items)} items):\n" + "\n".join(lines),
            "items":   items,
        })

    def get_last_phone(self) -> str:
        return self.get_recent_clipboard(n=3, category="phone_number")

    def get_last_link(self) -> str:
        return self.get_recent_clipboard(n=3, category="link")

    def get_last_email(self) -> str:
        return self.get_recent_clipboard(n=3, category="email")

    def label_last_item(self, label: str) -> str:
        data = self._load()
        if not data["items"]:
            return json.dumps({"status": "error", "message": "Clipboard history khali hai."})
        data["items"][-1]["label"] = label
        try:
            with open(CLIPBOARD_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return json.dumps({"status": "success", "message": f"Last clipboard item labelled: '{label}'"})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def search_clipboard(self, keyword: str) -> str:
        data  = self._load()
        kw    = keyword.lower()
        items = [i for i in data.get("items", [])
                 if kw in i["content"].lower() or kw in i.get("label", "").lower()]
        if not items:
            return json.dumps({"status": "not_found",
                               "message": f"'{keyword}' clipboard history mein nahi mila."})
        lines = [f"• [{i['time'][11:]}] {i['content'][:80]}" for i in reversed(items[-5:])]
        return json.dumps({"status": "success", "summary": "\n".join(lines)})

    # ------------------------------------------------------------------
    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "get_recent_clipboard",
                    "description": "Get recent clipboard history. Use for 'clipboard kya hai', 'maine kya copy kiya'.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "n":        {"type": "integer", "description": "Number of items (default 5)"},
                            "category": {"type": "string",  "description": "Filter by: phone_number, link, email, api_key, text"}
                        },
                        "required": []
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_last_phone",
                    "description": "Get last copied phone number. 'woh number jo copy kiya tha'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_last_link",
                    "description": "Get last copied link/URL.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "label_last_item",
                    "description": "Add a label to the last clipboard item.",
                    "parameters": {
                        "type": "object",
                        "properties": {"label": {"type": "string"}},
                        "required": ["label"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "search_clipboard",
                    "description": "Search clipboard history by keyword.",
                    "parameters": {
                        "type": "object",
                        "properties": {"keyword": {"type": "string"}},
                        "required": ["keyword"]
                    }
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {
            "get_recent_clipboard": self.get_recent_clipboard,
            "get_last_phone":       self.get_last_phone,
            "get_last_link":        self.get_last_link,
            "get_last_email":       self.get_last_email,
            "label_last_item":      self.label_last_item,
            "search_clipboard":     self.search_clipboard,
        }
