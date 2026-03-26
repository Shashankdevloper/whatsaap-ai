"""
skills/notes_skill.py
Smart notes with auto-categorization and keyword search.
Saved to C:\prosnal\memory\notes.json
"""
import os
import json
import re
from datetime import datetime
from typing import List, Dict, Any, Callable
from core.skill import Skill

MEMORY_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory")
NOTES_FILE = os.path.join(MEMORY_DIR, "notes.json")

CATEGORY_KEYWORDS = {
    "meeting":  ["meeting", "baithak", "call", "conference", "discussion", "baat"],
    "idea":     ["idea", "soch", "plan", "concept", "socha", "sochan"],
    "task":     ["task", "kaam", "todo", "karna hai", "complete", "finish", "submit"],
    "contact":  ["contact", "number", "phone", "email", "address", "pata"],
    "reminder": ["reminder", "yaad", "alert", "bhool", "mat bhoolna"],
    "password": ["password", "pass", "pin", "login"],
    "link":     ["http", "https", "www.", "link", "url", "website"],
}


def _detect_category(text: str) -> str:
    t = text.lower()
    for cat, kws in CATEGORY_KEYWORDS.items():
        if any(k in t for k in kws):
            return cat
    return "general"


class NotesSkill(Skill):

    @property
    def name(self) -> str:
        return "notes_skill"

    def _load(self) -> dict:
        os.makedirs(MEMORY_DIR, exist_ok=True)
        if os.path.exists(NOTES_FILE):
            try:
                with open(NOTES_FILE, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"notes": [], "next_id": 1}

    def _save(self, data: dict):
        with open(NOTES_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    # ------------------------------------------------------------------
    def save_note(self, content: str, category: str = "auto") -> str:
        try:
            data = self._load()
            if category == "auto" or not category:
                category = _detect_category(content)
            note = {
                "id":        data["next_id"],
                "content":   content,
                "category":  category,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "tags":      [],
            }
            data["notes"].append(note)
            data["next_id"] += 1
            self._save(data)
            return json.dumps({
                "status":  "success",
                "message": f"Note save ho gayi! ID #{note['id']}, category: {category}",
                "note":    note,
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def search_notes(self, keyword: str) -> str:
        try:
            data    = self._load()
            kw      = keyword.lower()
            matches = [n for n in data["notes"]
                       if kw in n["content"].lower()
                       or kw in n.get("category", "").lower()
                       or any(kw in t for t in n.get("tags", []))]
            if not matches:
                return json.dumps({"status": "not_found",
                                   "message": f"'{keyword}' se related koi note nahi mili."})
            lines = [f"#{n['id']} [{n['timestamp'][:10]}] [{n['category']}]: {n['content'][:120]}"
                     for n in reversed(matches[-5:])]
            return json.dumps({"status": "success", "summary": "\n".join(lines), "count": len(matches)})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def list_notes_by_category(self, category: str) -> str:
        try:
            data  = self._load()
            notes = [n for n in data["notes"] if n["category"] == category]
            if not notes:
                return json.dumps({"status": "not_found",
                                   "message": f"'{category}' category mein koi note nahi hai."})
            lines = [f"#{n['id']} {n['content'][:100]}" for n in reversed(notes[-8:])]
            return json.dumps({"status": "success",
                               "summary": f"{category} notes ({len(notes)} total):\n" + "\n".join(lines)})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def list_all_notes(self) -> str:
        try:
            data  = self._load()
            notes = data["notes"]
            if not notes:
                return json.dumps({"status": "success",
                                   "message": "Koi notes nahi hain abhi tak."})
            # Count by category
            from collections import Counter
            cats = Counter(n["category"] for n in notes)
            lines = [f"• {cat}: {cnt}" for cat, cnt in cats.most_common()]
            return json.dumps({
                "status":  "success",
                "summary": f"Total {len(notes)} notes:\n" + "\n".join(lines),
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def delete_note(self, note_id: int) -> str:
        try:
            data   = self._load()
            before = len(data["notes"])
            data["notes"] = [n for n in data["notes"] if n["id"] != int(note_id)]
            if len(data["notes"]) < before:
                self._save(data)
                return json.dumps({"status": "success",
                                   "message": f"Note #{note_id} delete ho gayi."})
            return json.dumps({"status": "not_found",
                               "message": f"Note #{note_id} nahi mili."})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    # ------------------------------------------------------------------
    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "save_note",
                    "description": "Save a note with auto-category. Use for 'note karo', 'likh lo'.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "content":  {"type": "string", "description": "Note content"},
                            "category": {"type": "string", "description": "Category (auto-detect if omitted)"}
                        },
                        "required": ["content"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "search_notes",
                    "description": "Search notes by keyword. 'notes mein X dhundo'.",
                    "parameters": {
                        "type": "object",
                        "properties": {"keyword": {"type": "string"}},
                        "required": ["keyword"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "list_all_notes",
                    "description": "List all notes by category count.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "list_notes_by_category",
                    "description": "List notes in a specific category.",
                    "parameters": {
                        "type": "object",
                        "properties": {"category": {"type": "string"}},
                        "required": ["category"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "delete_note",
                    "description": "Delete a note by ID.",
                    "parameters": {
                        "type": "object",
                        "properties": {"note_id": {"type": "integer"}},
                        "required": ["note_id"]
                    }
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {
            "save_note":               self.save_note,
            "search_notes":            self.search_notes,
            "list_all_notes":          self.list_all_notes,
            "list_notes_by_category":  self.list_notes_by_category,
            "delete_note":             self.delete_note,
        }
