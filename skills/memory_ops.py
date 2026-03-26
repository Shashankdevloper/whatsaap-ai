"""
skills/memory_ops.py
Smart categorized memory saved to C:\prosnal\memory\knowledge.json
Categories: api_keys, contacts, passwords, notes, general
"""
import os
import json
import re
from datetime import datetime
from typing import List, Dict, Any, Callable
from core.skill import Skill

MEMORY_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory")
KNOWLEDGE_FILE = os.path.join(MEMORY_DIR, "knowledge.json")

EMPTY_KB = {
    "api_keys":  [],
    "contacts":  [],
    "passwords": [],
    "notes":     [],
    "general":   [],
}


def _load_kb() -> dict:
    os.makedirs(MEMORY_DIR, exist_ok=True)
    if os.path.exists(KNOWLEDGE_FILE):
        try:
            with open(KNOWLEDGE_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {k: list(v) for k, v in EMPTY_KB.items()}


def _save_kb(kb: dict):
    os.makedirs(MEMORY_DIR, exist_ok=True)
    with open(KNOWLEDGE_FILE, "w", encoding="utf-8") as f:
        json.dump(kb, f, indent=2, ensure_ascii=False)


def _detect_category(text: str) -> str:
    """Detect best category from text keywords."""
    t = text.lower()
    if any(k in t for k in ["api", "key", "token", "secret", "gsk_", "sk-"]):
        return "api_keys"
    if any(k in t for k in ["number", "phone", "mobile", "contact", "whatsapp", "ka number"]):
        return "contacts"
    if any(k in t for k in ["password", "pass", "passcode", "pin"]):
        return "passwords"
    if any(k in t for k in ["note", "notes", "meeting", "todo", "task"]):
        return "notes"
    return "general"


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


class MemorySkill(Skill):

    @property
    def name(self) -> str:
        return "memory_skill"

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "smart_remember",
                    "description": "Save any information to memory. Auto-detects category. "
                                   "Use for 'yaad rakho', 'save this', 'remember'.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "text": {
                                "type": "string",
                                "description": "The full text to remember, e.g. 'Groq API key gsk_abc123' or 'Rahul ka number 9876543210'"
                            },
                            "category": {
                                "type": "string",
                                "enum": ["api_keys", "contacts", "passwords", "notes", "general", "auto"],
                                "description": "Category to save in. Use 'auto' to auto-detect."
                            }
                        },
                        "required": ["text"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "smart_search",
                    "description": "Search memory for any keyword. Searches smart category first.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "What to search for, e.g. 'groq api', 'rahul number', 'gmail password'"
                            }
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "list_all_knowledge",
                    "description": "List all saved memories with category counts. For 'kya kya yaad hai'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "forget_item",
                    "description": "Delete a memory item by keyword.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "keyword": {"type": "string", "description": "Keyword to match and delete"}
                        },
                        "required": ["keyword"]
                    }
                }
            },
            # Legacy compatibility
            {
                "type": "function",
                "function": {
                    "name": "remember_fact",
                    "description": "Store a key-value fact. Legacy.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "key":   {"type": "string"},
                            "value": {"type": "string"}
                        },
                        "required": ["key", "value"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "retrieve_memory",
                    "description": "Retrieve by key name. Legacy.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "item_name": {"type": "string"}
                        },
                        "required": ["item_name"]
                    }
                }
            },
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {
            "smart_remember":    self.smart_remember,
            "smart_search":      self.smart_search,
            "list_all_knowledge": self.list_all_knowledge,
            "forget_item":       self.forget_item,
            "remember_fact":     self.remember_fact,
            "retrieve_memory":   self.retrieve_memory,
        }

    # ------------------------------------------------------------------
    def smart_remember(self, text: str, category: str = "auto") -> str:
        try:
            kb = _load_kb()
            if category == "auto" or not category:
                category = _detect_category(text)

            entry = {"content": text, "added": _today()}
            today_ts = datetime.now().strftime("%Y-%m-%d %H:%M")

            # Enrich entry based on category
            if category == "api_keys":
                # Try to extract name and key
                m = re.search(r"^(.+?)\s+(api|key|token)\s+(?:hai\s+)?(.+)$", text, re.I)
                if m:
                    entry = {"name": m.group(1).strip() + " " + m.group(2), "value": m.group(3).strip(), "added": _today()}
                else:
                    entry = {"name": text.split()[0] if text.split() else "unknown", "value": text, "added": _today()}

            elif category == "contacts":
                m = re.search(r"(.+?)\s+(?:ka\s+)?(?:number|phone|mobile)\s+(?:hai\s+)?(\d{7,15})", text, re.I)
                if m:
                    entry = {"name": m.group(1).strip(), "number": m.group(2), "added": _today()}
                else:
                    entry = {"name": text, "number": "", "added": _today()}

            elif category == "passwords":
                m = re.search(r"(.+?)\s+(?:password|pass|passcode)\s+(?:hai\s+)?(.+)$", text, re.I)
                if m:
                    entry = {"name": m.group(1).strip(), "value": m.group(2).strip(), "added": _today()}
                else:
                    entry = {"name": text.split()[0] if text.split() else "unknown", "value": text, "added": _today()}

            elif category == "notes":
                entry = {"title": text[:50], "content": text, "added": _today()}

            kb[category].append(entry)
            _save_kb(kb)

            return json.dumps({
                "status": "success",
                "message": f"Yaad rakh liya! Category: {category}",
                "category": category,
                "entry": entry
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def smart_search(self, query: str) -> str:
        try:
            kb = _load_kb()
            q = query.lower()
            results = []

            # Determine priority category
            priority = _detect_category(q)

            # Search priority category first
            cats_ordered = [priority] + [c for c in kb.keys() if c != priority]

            for cat in cats_ordered:
                for entry in kb[cat]:
                    entry_str = json.dumps(entry, ensure_ascii=False).lower()
                    if q in entry_str or any(w in entry_str for w in q.split()):
                        results.append({"category": cat, "entry": entry})

            if not results:
                return json.dumps({"status": "not_found",
                                   "message": f"'{query}' ke baare mein kuch yaad nahi hai."})

            # Format top results
            lines = []
            for r in results[:5]:
                e = r["entry"]
                cat = r["category"]
                if cat == "contacts":
                    lines.append(f"{e.get('name', '')} – {e.get('number', e.get('content', ''))}")
                elif cat in ("api_keys", "passwords"):
                    lines.append(f"{e.get('name', '')} = {e.get('value', e.get('content', ''))}")
                elif cat == "notes":
                    lines.append(f"{e.get('title', '')}: {e.get('content', '')[:100]}")
                else:
                    lines.append(e.get("content", str(e))[:100])

            return json.dumps({
                "status": "success",
                "results": results[:5],
                "summary": "\n".join(lines)
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def list_all_knowledge(self) -> str:
        try:
            kb = _load_kb()
            lines = []
            total = 0
            for cat, items in kb.items():
                n = len(items)
                total += n
                if n:
                    lines.append(f"• {cat}: {n} item{'s' if n>1 else ''}")
            if not lines:
                return json.dumps({"status": "success",
                                   "message": "Abhi kuch yaad nahi hai. 'Yaad rakho' se save karo!"})
            summary = f"Mujhe {total} cheezein yaad hain:\n" + "\n".join(lines)
            return json.dumps({"status": "success", "summary": summary, "kb": kb})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def forget_item(self, keyword: str) -> str:
        try:
            kb = _load_kb()
            kw = keyword.lower()
            removed = 0
            for cat in kb:
                before = len(kb[cat])
                kb[cat] = [e for e in kb[cat]
                            if kw not in json.dumps(e, ensure_ascii=False).lower()]
                removed += before - len(kb[cat])
            _save_kb(kb)
            if removed:
                return json.dumps({"status": "success",
                                   "message": f"{removed} memory item(s) hata diya: '{keyword}'"})
            return json.dumps({"status": "not_found",
                               "message": f"'{keyword}' naam ki koi memory nahi mili."})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    # ------------------------------------------------------------------
    # Legacy wrappers (backward compatibility with existing tools schema)
    def remember_fact(self, key: str, value: str) -> str:
        return self.smart_remember(f"{key}: {value}")

    def retrieve_memory(self, item_name: str) -> str:
        return self.smart_search(item_name)
