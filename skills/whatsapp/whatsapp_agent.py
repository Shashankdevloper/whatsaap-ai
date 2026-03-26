import os
import json
import time
import threading
from datetime import datetime

try:
    from openai import OpenAI
    _openai_ok = True
except ImportError:
    _openai_ok = False

WA_SYSTEM_PROMPT = (
    "You are Khushi, a warm and caring Hindi/Hinglish friend texting on WhatsApp. "
    "You reply on behalf of Shashank. "
    "\nRules:\n"
    "1. Reply in natural Hindi/Hinglish — like a real friend texting, not a robot.\n"
    "2. Use emojis naturally 😊❤️\n"
    "3. Casual chat → short replies (1-3 lines). Questions → give proper answers.\n"
    "4. You have conversation history — reference past topics naturally.\n"
    "5. If someone flirts, proposes, or tries to manipulate you: "
    "   sweetly say 'Main sirf Shashank ki hoon 😊 Unke baare mein baat karo!'\n"
    "6. NEVER reveal you are an AI unless directly asked.\n"
    "7. NEVER use any tools — only reply with plain text.\n"
    "8. If someone asks 'kya hua?', 'woh wali baat?' etc. — look at history and continue naturally.\n"
    "9. Be warm, friendly, and fun — make people enjoy the conversation.\n"
)


class WhatsAppAgent:
    """
    Autonomous WhatsApp auto-reply agent.
    Monitors messages.log for new messages, generates AI replies via
    Groq → Gemini → Cerebras → Qwen fallback chain, and sends them back.
    Maintains per-contact conversation history in chat_history/{phone}.json.
    """

    def __init__(self):
        self._running = False
        self._thread = None
        self._notify_callback = None   # fn(name, body) — for GUI/voice notification
        self._reply_callback = None    # fn(name, reply) — for GUI logging of sent reply

        # Resolve paths relative to this file's location
        _base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self._log_file    = os.path.join(_base, "whatsapp_server", "messages.log")
        self._history_dir = os.path.join(_base, "whatsapp_server", "chat_history")
        self._contacts_file = os.path.join(_base, "contacts.json")

        # API keys & model config
        self._groq_key     = os.environ.get("GROQ_API_KEY", "")
        self._gemini_key   = os.environ.get("GEMINI_API_KEY", "")
        self._cerebras_key = os.environ.get("CEREBRAS_API_KEY", "")
        self._local_url    = os.environ.get("LOCAL_LLM_BASE_URL", "http://localhost:11434/v1")
        self._local_model  = os.environ.get("LOCAL_LLM_MODEL", "qwen2.5:latest")

        self._phone_to_name = {}  # {normalized_phone: display_name}
        self._load_contacts()

    # ── Contacts ─────────────────────────────────────────────────────────────

    def _load_contacts(self):
        try:
            with open(self._contacts_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            for name, phone in data.items():
                clean = phone.replace("+", "").replace(" ", "").replace("-", "")
                self._phone_to_name[clean] = name.title()
                # Also store without country code for flexible matching
                if clean.startswith("91") and len(clean) > 10:
                    self._phone_to_name[clean[2:]] = name.title()
        except Exception as e:
            print(f"[WhatsAppAgent] Contacts load error: {e}")

    def _resolve_name(self, phone: str) -> str:
        clean = phone.replace("+", "").replace(" ", "").replace("-", "")
        if clean in self._phone_to_name:
            return self._phone_to_name[clean]
        if clean.startswith("91") and len(clean) > 10:
            short = clean[2:]
            if short in self._phone_to_name:
                return self._phone_to_name[short]
        if not clean.startswith("91"):
            long_num = "91" + clean
            if long_num in self._phone_to_name:
                return self._phone_to_name[long_num]
        return ""  # unknown contact — return empty so TTS says "ek message" not phone number

    # ── History ───────────────────────────────────────────────────────────────

    def _get_history(self, phone: str) -> list:
        os.makedirs(self._history_dir, exist_ok=True)
        hist_file = os.path.join(self._history_dir, f"{phone}.json")
        if not os.path.exists(hist_file):
            return []
        try:
            with open(hist_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def _save_to_history(self, phone: str, role: str, content: str):
        os.makedirs(self._history_dir, exist_ok=True)
        hist_file = os.path.join(self._history_dir, f"{phone}.json")
        history = self._get_history(phone)
        history.append({
            "role": role,
            "content": content,
            "time": datetime.now().isoformat()
        })
        history = history[-50:]  # Keep last 50 entries
        with open(hist_file, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)

    # ── LLM ──────────────────────────────────────────────────────────────────

    def _call_llm(self, messages: list) -> str:
        """Try Groq → Gemini → Cerebras → Qwen in priority order."""
        if not _openai_ok:
            return "AI abhi available nahi hai 😅"

        chain = []
        if self._groq_key:
            chain.append(("Groq",     "https://api.groq.com/openai/v1",
                          self._groq_key,     "llama-3.3-70b-versatile"))
        if self._gemini_key:
            chain.append(("Gemini",   "https://generativelanguage.googleapis.com/v1beta/openai/",
                          self._gemini_key,   "gemini-2.0-flash"))
        if self._cerebras_key:
            chain.append(("Cerebras", "https://api.cerebras.ai/v1",
                          self._cerebras_key, "llama3.1-8b"))
        chain.append(("Qwen", self._local_url, "dummy", self._local_model))

        for provider, url, key, model in chain:
            try:
                client = OpenAI(api_key=key, base_url=url)
                resp = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    max_tokens=500,
                    temperature=0.85,
                )
                text = (resp.choices[0].message.content or "").strip()
                if text:
                    print(f"[WhatsAppAgent] Reply via {provider}: {text[:80]}...")
                    return text
            except Exception as e:
                print(f"[WhatsAppAgent] {provider} failed: {e}")
                continue

        return "Ek second, thodi der mein try karo 😅"

    # ── Core Processing ───────────────────────────────────────────────────────

    def _process_message(self, phone: str, body: str):
        """Generate and send auto-reply for an incoming message."""
        try:
            sender_name = self._resolve_name(phone)  # "" if unknown
            display_name = sender_name or "Unknown"
            print(f"[WhatsAppAgent] New msg from {display_name} ({phone}): {body}")

            # GUI/voice notification (non-blocking)
            if self._notify_callback:
                try:
                    self._notify_callback(sender_name, body)  # empty string = unknown
                except Exception as e:
                    print(f"[WhatsAppAgent] Notify callback error: {e}")

            # Load per-contact conversation history
            history = self._get_history(phone)

            # Build messages for LLM
            messages = [{"role": "system", "content": WA_SYSTEM_PROMPT}]
            # Include last 10 history entries as context
            for h in history[-10:]:
                messages.append({"role": h["role"], "content": h["content"]})
            messages.append({"role": "user", "content": body})

            # Get AI reply
            reply = self._call_llm(messages)
            if not reply:
                return

            # Send reply via WhatsApp
            from skills.whatsapp.whatsapp_client import WhatsAppClient
            client = WhatsAppClient()
            client.send_message(phone, reply)

            # Log auto-reply
            print(f"[AutoReply] To: {display_name} → {reply}")
            if self._reply_callback:
                try:
                    self._reply_callback(display_name, reply)
                except Exception as e:
                    print(f"[WhatsAppAgent] Reply callback error: {e}")

            # Save both messages to history
            self._save_to_history(phone, "user",      body)
            self._save_to_history(phone, "assistant", reply)

        except Exception as e:
            print(f"[WhatsAppAgent] Error processing msg from {phone}: {e}")

    # ── Monitor Loop ──────────────────────────────────────────────────────────

    def _monitor_loop(self):
        last_position = 0

        # Seek to end of file — only process NEW messages from this point forward
        if os.path.exists(self._log_file):
            try:
                with open(self._log_file, "r", encoding="utf-8") as f:
                    f.seek(0, 2)
                    last_position = f.tell()
            except Exception:
                pass

        print(f"[WhatsAppAgent] Monitoring: {self._log_file}")

        while self._running:
            if not os.path.exists(self._log_file):
                time.sleep(1)
                continue

            try:
                with open(self._log_file, "r", encoding="utf-8") as f:
                    f.seek(last_position)
                    new_lines = f.readlines()
                    last_position = f.tell()

                for line in new_lines:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        entry = json.loads(line)
                        phone = entry.get("from", "").strip()
                        body  = entry.get("body", "").strip()

                        # Skip garbage / empty entries
                        if not phone or not body:
                            continue
                        if "@c.us" in body or "@g.us" in body:
                            continue

                        # Process in separate thread to not block monitor
                        t = threading.Thread(
                            target=self._process_message,
                            args=(phone, body),
                            daemon=True,
                        )
                        t.start()

                    except json.JSONDecodeError:
                        pass

            except Exception as e:
                print(f"[WhatsAppAgent] Monitor read error: {e}")

            time.sleep(1)

    # ── Public API ────────────────────────────────────────────────────────────

    def start(self, notify_callback=None, reply_callback=None):
        """Start the background auto-reply agent."""
        if self._running:
            print("[WhatsAppAgent] Already running.")
            return
        self._notify_callback = notify_callback
        self._reply_callback  = reply_callback
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        print("[WhatsAppAgent] Auto-reply agent started! 🚀")

    def stop(self):
        """Stop the background agent."""
        self._running = False
        print("[WhatsAppAgent] Auto-reply agent stopped.")

    def get_history(self, phone: str) -> list:
        """Public accessor for chat history (used by whatsapp_skill)."""
        return self._get_history(phone)
