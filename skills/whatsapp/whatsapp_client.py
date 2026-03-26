import os
import requests
import json
from datetime import datetime

_BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHAT_HISTORY_DIR = os.path.join(_BASE, "whatsapp_server", "chat_history")


class WhatsAppClient:
    def __init__(self):
        self.api_url = "http://localhost:3001"

    def send_message(self, phone_number, message):
        """
        Sends a message to a specific phone number via local Node.js engine.
        """
        try:
            response = requests.post(f"{self.api_url}/send", json={
                "phone": phone_number,
                "message": message
            }, timeout=20)
            
            if response.status_code == 200:
                print(f"[WhatsApp Engine] Message sent smoothly to {phone_number}")
                return f"Message sent to {phone_number}"
            else:
                err = response.json().get("error", "Unknown error")
                print(f"[WhatsApp Engine] Error: {err}")
                return f"Failed to send message: {err}"
        except Exception as e:
            print(f"[WhatsApp Engine] Connection Error: {e}")
            return f"Failed to connect to local WhatsApp engine: {e}"

    def read_messages(self, phone_number):
        """
        Reads recent messages from a specific contact by parsing the log file.
        This is kept for direct query support (e.g. read last messages).
        """
        try:
            log_file = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "whatsapp_server", "messages.log")
            if not os.path.exists(log_file):
                return "Koi messages nahi mile server par."

            target = phone_number.replace("+", "").replace(" ", "").replace("-", "")
            if target.startswith("91") and len(target) > 10:
                target = target[2:]

            messages = []
            with open(log_file, "r") as f:
                for line in f:
                    try:
                        entry = json.loads(line)
                        sender_raw = entry.get("from", "").replace("+", "")
                        if sender_raw.startswith("91") and len(sender_raw) > 10:
                            sender_raw = sender_raw[2:]
                            
                        if target in sender_raw or sender_raw in target:
                            messages.append(entry.get("body", ""))
                    except:
                        pass
            
            if not messages:
                return "Koi naye messages nahi mile."
            
            return "\\n".join(messages[-5:])
        except Exception as e:
            return f"Failed to read messages: {e}"

    def send_file(self, phone_number, file_path):
        """
        Placeholder in the new smooth engine.
        """
        return "File bhejna abis naye smooth engine me off kiya gaya hai."

    def get_history(self, phone: str) -> list:
        """Load per-contact AI conversation history from chat_history/{phone}.json."""
        phone = phone.replace("+", "").replace(" ", "").replace("-", "")
        os.makedirs(CHAT_HISTORY_DIR, exist_ok=True)
        hist_file = os.path.join(CHAT_HISTORY_DIR, f"{phone}.json")
        if not os.path.exists(hist_file):
            return []
        try:
            with open(hist_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def save_to_history(self, phone: str, role: str, content: str):
        """Append a message to chat_history/{phone}.json."""
        phone = phone.replace("+", "").replace(" ", "").replace("-", "")
        os.makedirs(CHAT_HISTORY_DIR, exist_ok=True)
        hist_file = os.path.join(CHAT_HISTORY_DIR, f"{phone}.json")
        history = self.get_history(phone)
        history.append({
            "role": role,
            "content": content,
            "time": datetime.now().isoformat(),
        })
        history = history[-50:]  # Keep last 50 entries
        with open(hist_file, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)