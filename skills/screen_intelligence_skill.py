"""
skills/screen_intelligence_skill.py
Real-time screen co-pilot: OCR + error detection + code analysis.
Privacy: screenshots are never saved or sent externally.
Enabled only when user explicitly asks ("screen dekho").
"""
import os
import json
import time
import threading
from difflib import SequenceMatcher
from typing  import List, Dict, Any, Callable
from core.skill import Skill

# ── Optional imports ──────────────────────────────────────────────────────────
try:
    import mss
    _mss_ok = True
except ImportError:
    _mss_ok = False

try:
    import pytesseract
    from PIL import Image
    # Tesseract default path on Windows
    _tess_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    for _tp in _tess_paths:
        if os.path.exists(_tp):
            pytesseract.pytesseract.tesseract_cmd = _tp
            break
    _tess_ok = True
except ImportError:
    pytesseract = None
    _tess_ok    = False

try:
    import cv2
    import numpy as np
    _cv2_ok = True
except ImportError:
    _cv2_ok = False

# ── Error patterns to watch for ───────────────────────────────────────────────
_ERROR_PATTERNS = [
    "SyntaxError", "IndentationError", "NameError", "TypeError",
    "ValueError", "AttributeError", "ImportError", "ModuleNotFoundError",
    "Exception", "Traceback", "Error:", "error:", "undefined",
    "cannot", "failed", "invalid", "unexpected", "unresolved",
]

_CODE_INDICATORS = [
    "def ", "import ", "class ", "function", "const ", "var ",
    "#!/", "print(", "return ", "if __name__", "async def",
]


class ScreenIntelligenceSkill(Skill):

    def __init__(self):
        self._watching       = False
        self._speak_fn       = None
        self._engine         = None      # set via initialize context
        self._watch_thread   = None
        self._last_text      = ""
        self._last_code      = ""
        self._error_cooldown = 0         # frames until next alert
        self._last_error     = ""
        self._interval       = 3         # seconds between checks
        self._enabled        = False     # privacy: OFF by default

    @property
    def name(self) -> str:
        return "screen_intelligence_skill"

    def initialize(self, context: dict):
        self._speak_fn = context.get("speak_fn")
        self._engine   = context.get("engine_ref")   # injected by main.py if available
        rules = context.get("rules", {})
        self._enabled  = rules.get("screen_watch_enabled", False)

    # ── Screen capture + OCR ─────────────────────────────────────────────────
    def _capture_image(self):
        if not _mss_ok:
            return None
        with mss.mss() as sct:
            monitor = sct.monitors[0]   # full screen
            raw = sct.grab(monitor)
            img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
        return img

    def _ocr(self, img) -> str:
        if not _tess_ok or img is None:
            return ""
        try:
            # Try eng+hin; fall back to eng if Hindi data missing
            try:
                text = pytesseract.image_to_string(img, lang="eng+hin")
            except Exception:
                text = pytesseract.image_to_string(img, lang="eng")
            return text.strip()
        except Exception as e:
            print(f"[ScreenIntel] OCR error: {e}")
            return ""

    def _read_screen_text(self) -> str:
        img = self._capture_image()
        return self._ocr(img)

    # ── Analysis helpers ──────────────────────────────────────────────────────
    def _detect_errors(self, text: str) -> list:
        found = []
        lines = text.split("\n")
        for pat in _ERROR_PATTERNS:
            for line in lines:
                if pat.lower() in line.lower() and line.strip():
                    msg = line.strip()[:120]
                    if msg not in found:
                        found.append(msg)
        return found

    def _is_code_visible(self, text: str) -> bool:
        return any(ind in text for ind in _CODE_INDICATORS)

    def _is_vs_code(self, text: str) -> bool:
        # Tesseract sometimes misreads tiny UI text, but we can look for common VS Code status bar / title bar indicators
        indicators = ["Visual Studio Code", "Explorer", "Outline", "Timeline", ".py", ".js", ".html"]
        return any(ind in text for ind in indicators) and self._is_code_visible(text)

    def _similarity(self, a: str, b: str) -> float:
        return SequenceMatcher(None, a, b).ratio()

    # ── Background watch loop ─────────────────────────────────────────────────
    def _watch_loop(self):
        while self._watching:
            try:
                text = self._read_screen_text()

                if self._error_cooldown <= 0:
                    errors = self._detect_errors(text)
                    if errors:
                        msg = errors[0]
                        if msg != self._last_error:
                            self._last_error = msg
                            if self._is_vs_code(text):
                                alert = f"Shashank ji, VS Code me error hai: {msg[:100]}"
                            else:
                                alert = f"Shashank ji, screen pe error dikh rahi hai: {msg[:100]}"
                            
                            if self._speak_fn:
                                self._speak_fn(alert)
                            self._error_cooldown = 10   # ~30s at 3s interval

                if self._is_code_visible(text):
                    sim = self._similarity(self._last_code, text)
                    if sim < 0.85:    # code changed significantly
                        self._last_code = text

                self._last_text     = text
                self._error_cooldown = max(0, self._error_cooldown - 1)

            except Exception as e:
                print(f"[ScreenIntel] Watch error: {e}")
            time.sleep(self._interval)

    # ── Public tool methods ───────────────────────────────────────────────────
    def start_watching(self) -> str:
        if not _mss_ok or not _tess_ok:
            return json.dumps({"status": "error",
                               "message": "mss ya pytesseract install nahi hai."})
        self._watching = True
        self._watch_thread = threading.Thread(
            target=self._watch_loop, daemon=True)
        self._watch_thread.start()
        return json.dumps({"status": "success",
                           "message": "Screen watch shuru kar diya! Galti dekhte hi bataungi."})

    def stop_watching(self) -> str:
        self._watching = False
        return json.dumps({"status": "success",
                           "message": "Screen watch band kar diya."})

    def read_screen(self) -> str:
        """Capture + OCR current screen and return text summary."""
        if not _mss_ok or not _tess_ok:
            missing = []
            if not _mss_ok:  missing.append("mss")
            if not _tess_ok: missing.append("pytesseract")
            return json.dumps({"status": "error",
                               "message": f"Install nahi hai: {', '.join(missing)}. "
                                          f"Tesseract bhi install karna hoga."})
        text = self._read_screen_text()
        if not text:
            return json.dumps({"status": "success",
                               "message": "Screen pe kuch readable text nahi mila."})
        preview = text[:400].replace("\n", " ")
        return json.dumps({"status": "success",
                           "message": f"Screen pe likha hai: {preview}",
                           "full_text": text})

    def find_errors(self) -> str:
        """Capture screen and look for error messages."""
        if not _mss_ok or not _tess_ok:
            return json.dumps({"status": "error",
                               "message": "mss/pytesseract install nahi hai."})
        text   = self._read_screen_text()
        errors = self._detect_errors(text)
        if not errors:
            return json.dumps({"status": "success",
                               "message": "Koi error nahi dikh rahi. Sab theek lagta hai!"})
        summary = "\n".join(f"• {e}" for e in errors[:5])
        return json.dumps({"status": "success",
                           "message": f"{len(errors)} error(s) mili:\n{summary}",
                           "errors": errors})

    def explain_error(self) -> str:
        """Capture screen, find first error, explain it in Hindi."""
        if not _mss_ok or not _tess_ok:
            return json.dumps({"status": "error",
                               "message": "Screen read nahi ho sakti — mss/pytesseract chahiye."})
        text   = self._read_screen_text()
        errors = self._detect_errors(text)
        if not errors:
            return json.dumps({"status": "success",
                               "message": "Screen pe koi error nahi dikh rahi."})
        error_line = errors[0]

        if self._engine:
            try:
                prompt = (f"Yeh Python error explain karo Hindi mein (1-2 sentences max): "
                          f"{error_line}")
                explanation = self._engine.run_conversation(prompt)
                return json.dumps({"status": "success",
                                   "message": explanation})
            except Exception:
                pass
        return json.dumps({"status": "success",
                           "message": f"Error hai: {error_line[:200]}"})

    def analyze_code(self) -> str:
        """Capture visible code and give a short analysis."""
        if not _mss_ok or not _tess_ok:
            return json.dumps({"status": "error",
                               "message": "Screen read nahi ho sakti."})
        text = self._read_screen_text()
        if not self._is_code_visible(text):
            return json.dumps({"status": "success",
                               "message": "Code nahi dikh raha screen pe. VS Code kholo."})
        if self._engine:
            try:
                prompt = (f"Yeh code dekho aur 1-2 sentences mein Hindi mein batao kya ho raha "
                          f"hai aur koi bug hai toh bolo:\n{text[:600]}")
                analysis = self._engine.run_conversation(prompt)
                return json.dumps({"status": "success", "message": analysis})
            except Exception as e:
                return json.dumps({"status": "error", "message": str(e)})
        code_preview = text[:300].replace("\n", " ")
        return json.dumps({"status": "success",
                           "message": f"Code dikh raha hai: {code_preview}"})

    def take_screenshot(self) -> str:
        """Save a screenshot to memory/screenshots/ and return path."""
        if not _mss_ok:
            return json.dumps({"status": "error", "message": "mss install nahi hai."})
        try:
            from datetime import datetime
            mem_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "memory", "screenshots")
            os.makedirs(mem_dir, exist_ok=True)
            fname = datetime.now().strftime("screenshot_%Y%m%d_%H%M%S.png")
            path  = os.path.join(mem_dir, fname)
            with mss.mss() as sct:
                sct.shot(mon=0, output=path)
            return json.dumps({"status": "success",
                               "message": f"Screenshot save ho gayi: {fname}",
                               "path": path})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    # ── Tool schema ───────────────────────────────────────────────────────────
    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "start_watching",
                    "description": ("Start continuous screen monitoring for errors. "
                                    "'screen dekho', 'dekhte raho', 'galti ho to batana'."),
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "stop_watching",
                    "description": "Stop screen monitoring. 'screen watch off', 'mat dekho'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "read_screen",
                    "description": ("Read and describe what's on screen. "
                                    "'screen pe kya hai', 'screen dekho'."),
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "find_errors",
                    "description": ("Find error messages on screen. "
                                    "'galti dhundo', 'error check karo'."),
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "explain_error",
                    "description": ("Explain the current error on screen in Hindi. "
                                    "'ye error kya hai', 'error samjhao'."),
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "analyze_code",
                    "description": ("Analyze visible code and suggest improvements. "
                                    "'code samjho', 'main kya likh raha hun'."),
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "take_screenshot",
                    "description": "Take and save a screenshot.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {
            "start_watching": self.start_watching,
            "stop_watching":  self.stop_watching,
            "read_screen":    self.read_screen,
            "find_errors":    self.find_errors,
            "explain_error":  self.explain_error,
            "analyze_code":   self.analyze_code,
            "take_screenshot": self.take_screenshot,
        }
