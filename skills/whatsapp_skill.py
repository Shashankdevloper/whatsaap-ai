from core.skill import Skill
import json
import os
import re
import threading
import time
from skills.whatsapp.whatsapp_client import WhatsAppClient


class WhatsappSkill(Skill):
    """
    Smart WhatsApp Skill:
    - Name se search (case insensitive + partial match)
    - Phone number se direct
    - Background monitor — naye message pe notify
    - Send, Read, File sab support
    """

    def __init__(self):
        self.contacts = self._load_contacts()
        self.client = None
        self._notify_callback = None
        self._monitor_thread = None
        self._monitor_running = False
        self._last_seen = {}

    @property
    def name(self):
        return "whatsapp_skill"

    def _load_contacts(self):
        contacts_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "contacts.json")
        try:
            with open(contacts_path, 'r') as f:
                data = json.load(f)
                return {k.lower(): v for k, v in data.items()}
        except Exception as e:
            print(f"[WhatsApp] Error loading contacts: {e}")
            return {}

    def _get_client(self):
        if not self.client:
            self.client = WhatsAppClient()
        return self.client

    def _resolve_contact(self, contact_name: str):
        """
        Smart contact resolution:
        1. Direct phone number extraction from query (10-13 digits)
        2. Exact match (case insensitive)
        3. Partial match — "anupam" matches "anupam sir"
        4. Word match — any word in query matches any word in key
        Returns: (phone_number, matched_name) or (None, None)
        """
        import re
        raw = contact_name.strip()

        # 1. Direct phone number extraction
        nums = re.sub(r'\D', '', raw)
        if len(nums) >= 10:
            if len(nums) == 10 and not nums.startswith("91"):
                nums = "91" + nums
            return nums, nums

        query = raw.lower()

        # 2. Exact match
        if query in self.contacts:
            return self.contacts[query], query

        # 3. Partial match
        for key, phone in self.contacts.items():
            if query in key or key in query:
                return phone, key

        # 4. Word-level match
        query_words = set(query.split())
        for key, phone in self.contacts.items():
            key_words = set(key.split())
            if query_words & key_words:
                return phone, key

        return None, None

    def set_notify_callback(self, callback):
        """
        Set TTS callback for new message alerts.
        In main.py after loading skills:
            skill = registry.get_skill("whatsapp_skill")
            skill.set_notify_callback(
                lambda sender, msg: tts.speak(f"Shashank ji, {sender} ka message aaya: {msg}")
            )
        """
        self._notify_callback = callback

    def start_monitor(self, contacts_to_watch=None, interval=30):
        if self._monitor_running:
            return json.dumps({"status": "success", "message": "Monitor pehle se chal raha hai."})
        self._monitor_running = True
        watch_list = contacts_to_watch or list(self.contacts.keys())
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop, args=(watch_list, interval), daemon=True)
        self._monitor_thread.start()
        print(f"[WhatsApp] Monitor started for: {watch_list}")
        return json.dumps({"status": "success", "message": f"WhatsApp monitor shuru — {len(watch_list)} contacts watch ho rahe hain."})

    def stop_monitor(self):
        self._monitor_running = False
        return json.dumps({"status": "success", "message": "WhatsApp monitor band ho gaya."})

    def _monitor_loop(self, watch_list, interval):
        import os
        import json
        
        log_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "whatsapp_server", "messages.log")
        last_position = 0
        
        # Seek to the end of the file when starting so we only process NEW messages
        if os.path.exists(log_file):
            try:
                with open(log_file, "r", encoding="utf-8") as f:
                    f.seek(0, 2)
                    last_position = f.tell()
            except:
                pass
                
        while self._monitor_running:
            if not os.path.exists(log_file):
                time.sleep(1)
                continue
                
            try:
                with open(log_file, "r", encoding="utf-8") as f:
                    f.seek(last_position)
                    new_lines = f.readlines()
                    last_position = f.tell()
                    
                for line in new_lines:
                    try:
                        entry = json.loads(line)
                        sender_phone = entry.get("from", "").replace("+", "")
                        if sender_phone.startswith("91") and len(sender_phone) > 10:
                            sender_phone = sender_phone[2:]
                        
                        body = entry.get("body", "")
                        
                        # Find matching name if any
                        matched_name = sender_phone
                        for name, phone in self.contacts.items():
                            fmt_phone = phone.replace("+", "").replace(" ", "")
                            if fmt_phone.startswith("91") and len(fmt_phone) > 10:
                                fmt_phone = fmt_phone[2:]
                                
                            if fmt_phone == sender_phone or sender_phone in fmt_phone:
                                matched_name = name.title()
                                break

                        print(f"[WhatsApp Engine] New background message from {matched_name}: {body}")
                        if self._notify_callback:
                            try:
                                self._notify_callback(matched_name, body)
                            except Exception as e:
                                print(f"[WhatsApp Engine] Notify error: {e}")
                                
                    except json.JSONDecodeError:
                        pass
                        
            except Exception as e:
                print(f"[WhatsApp Engine] Monitor read error: {e}")
                
            time.sleep(1) # High speed headless monitoring

    def get_tools(self):
        return [
            {
                "type": "function",
                "function": {
                    "name": "send_whatsapp_message",
                    "description": (
                        "Send a WhatsApp message. Accepts contact name (any case, partial ok) or phone number. "
                        "Examples: 'Anupam Sir', 'anupam', 'ANUPAM', '9876543210'."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "contact_name": {"type": "string", "description": "Contact name (any case/partial) or phone number."},
                            "message": {"type": "string", "description": "Message text to send."}
                        },
                        "required": ["contact_name", "message"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "read_whatsapp_messages",
                    "description": (
                        "Read recent WhatsApp messages from a contact. "
                        "Use for: 'X ki last baat batao', 'X ke messages padho', 'X ne kya likha', 'hamari last chat X se'. "
                        "Accepts name (any case/partial) or phone number."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "contact_name": {"type": "string", "description": "Contact name (any case/partial) or phone number."}
                        },
                        "required": ["contact_name"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "send_whatsapp_file",
                    "description": "Send a file (image/video/document) to a WhatsApp contact.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "contact_name": {"type": "string", "description": "Contact name or phone number."},
                            "file_path": {"type": "string", "description": "Absolute path to the file."}
                        },
                        "required": ["contact_name", "file_path"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "start_whatsapp_monitor",
                    "description": "Start background WhatsApp monitor — auto-notify when new messages arrive.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "interval": {"type": "integer", "description": "Check interval seconds (default 30)."}
                        },
                        "required": [],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "stop_whatsapp_monitor",
                    "description": "Stop the WhatsApp background monitor.",
                    "parameters": {"type": "object", "properties": {}, "required": []},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_whatsapp_chat_history",
                    "description": (
                        "Read the AI conversation history with a WhatsApp contact. "
                        "Use for: 'X se pichli baat batao', 'X ke saath kya hua tha', 'history dikhao'. "
                        "Accepts name (any case/partial) or phone number."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "contact_name": {"type": "string", "description": "Contact name or phone number."}
                        },
                        "required": ["contact_name"],
                    },
                },
            },
        ]

    def get_functions(self):
        return {
            "send_whatsapp_message":    self.send_whatsapp_message,
            "read_whatsapp_messages":   self.read_whatsapp_messages,
            "send_whatsapp_file":       self.send_whatsapp_file,
            "start_whatsapp_monitor":   self.start_whatsapp_monitor,
            "stop_whatsapp_monitor":    self.stop_monitor,
            "get_whatsapp_chat_history": self.get_whatsapp_chat_history,
        }

    def send_whatsapp_message(self, contact_name, message):
        phone, matched = self._resolve_contact(contact_name)
        if not phone:
            return f"'{contact_name}' contacts mein nahi mila. Available: {list(self.contacts.keys())}"
        print(f"[WhatsApp] Sending to {matched} ({phone}): {message}")
        try:
            self._get_client().send_message(phone, message)
            import random
            names = ["Shashank ji", "Shashank bhai", "dear"]
            return json.dumps({"status": "success",
                               "message": f"Message bhej di {random.choice(names)}! ✅"})
        except Exception as e:
            return json.dumps({"status": "error", "message": f"Message nahi gayi: {e}"})

    def read_whatsapp_messages(self, contact_name):
        phone, matched = self._resolve_contact(contact_name)
        if not phone:
            return f"'{contact_name}' contacts mein nahi mila. Available: {list(self.contacts.keys())}"
        print(f"[WhatsApp] Reading from {matched} ({phone})")
        try:
            return self._get_client().read_messages(phone)
        except Exception as e:
            return f"Error reading messages: {e}"

    def send_whatsapp_file(self, contact_name, file_path):
        phone, matched = self._resolve_contact(contact_name)
        if not phone:
            return f"'{contact_name}' contacts mein nahi mila."
        try:
            return self._get_client().send_file(phone, file_path)
        except Exception as e:
            return f"Error sending file: {e}"

    def start_whatsapp_monitor(self, interval=30):
        return self.start_monitor(interval=interval)

    def get_whatsapp_chat_history(self, contact_name):
        """Read AI conversation history stored for a contact."""
        phone, matched = self._resolve_contact(contact_name)
        if not phone:
            return f"'{contact_name}' contacts mein nahi mila."
        import os as _os
        hist_dir = _os.path.join(_os.path.dirname(_os.path.dirname(__file__)),
                                 "whatsapp_server", "chat_history")
        hist_file = _os.path.join(hist_dir, f"{phone}.json")
        if not _os.path.exists(hist_file):
            return f"{matched} ke saath abhi tak koi history nahi hai."
        try:
            with open(hist_file, "r", encoding="utf-8") as f:
                history = json.load(f)
            if not history:
                return f"{matched} ke saath koi history nahi mili."
            lines = []
            for h in history[-10:]:
                role = "You" if h["role"] == "user" else "Khushi"
                lines.append(f"{role}: {h['content']}")
            return f"{matched} ke saath pichli baatein:\n" + "\n".join(lines)
        except Exception as e:
            return f"History read karne mein error: {e}"