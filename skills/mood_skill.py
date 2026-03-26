"""
skills/mood_skill.py
Analyse voice audio for mood detection using librosa.
Saves mood log to C:\prosnal\memory\mood_log.json
"""
import os
import json
import threading
from datetime import datetime
from typing import List, Dict, Any, Callable
from core.skill import Skill

try:
    import librosa
    import numpy as np
    _librosa_ok = True
except ImportError:
    _librosa_ok = False
    print("[MoodSkill] librosa not available — mood detection disabled.")

MEMORY_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory")
MOOD_LOG    = os.path.join(MEMORY_DIR, "mood_log.json")

MOOD_RESPONSES = {
    "happy":    "Aap bahut khush lag rahe hain aaj Shashank ji! Ye dekhkar dil khush ho gaya!",
    "sad":      "Lagta hai kuch pareshan hain — batao kya hua? Main sun rahi hoon.",
    "stressed": "Bahut kaam kar liya Shashank ji — 5 minute break lo, please!",
    "tired":    "Neend aa rahi hai kya? Thoda rest karo, kaam kal bhi hoga!",
    "neutral":  "",
}


class MoodSkill(Skill):

    def __init__(self):
        self._current_mood     = "neutral"
        self._last_commented   = None        # datetime of last voice comment
        self._speak_fn         = None
        self._comment_interval = 600         # seconds between mood comments (10 min)

    @property
    def name(self) -> str:
        return "mood_skill"

    def initialize(self, context: dict):
        self._speak_fn = context.get("speak_fn")

    # ------------------------------------------------------------------
    def detect_from_file(self, audio_path: str) -> str:
        """
        Analyse a WAV file and return mood string.
        Called by voice.py after each voice recognition.
        """
        if not _librosa_ok or not os.path.exists(audio_path):
            return "neutral"
        try:
            y, sr = librosa.load(audio_path, sr=None)

            pitches, _ = librosa.piptrack(y=y, sr=sr)
            pitch  = float(np.mean(pitches[pitches > 0])) if np.any(pitches > 0) else 0.0
            energy = float(np.mean(librosa.feature.rms(y=y)))
            tempo  = float(librosa.beat.beat_track(y=y, sr=sr)[0])

            if pitch > 200 and energy > 0.05:
                mood = "happy"
            elif pitch < 150 and energy < 0.02:
                mood = "sad"
            elif tempo > 120 and energy > 0.08:
                mood = "stressed"
            elif energy < 0.015:
                mood = "tired"
            else:
                mood = "neutral"

            self._log_mood(mood)
            self._maybe_comment(mood)
            self._current_mood = mood
            return mood

        except Exception as e:
            print(f"[MoodSkill] Analysis error: {e}")
            return "neutral"

    def _maybe_comment(self, mood: str):
        """Speak mood comment only when mood changes and enough time has passed."""
        if mood == "neutral" or mood == self._current_mood:
            return
        now = datetime.now()
        if self._last_commented:
            elapsed = (now - self._last_commented).total_seconds()
            if elapsed < self._comment_interval:
                return
        msg = MOOD_RESPONSES.get(mood, "")
        if msg and self._speak_fn:
            self._last_commented = now
            threading.Thread(target=self._speak_fn, args=(msg,), daemon=True).start()

    def _log_mood(self, mood: str):
        os.makedirs(MEMORY_DIR, exist_ok=True)
        log = []
        if os.path.exists(MOOD_LOG):
            try:
                with open(MOOD_LOG, encoding="utf-8") as f:
                    log = json.load(f)
            except Exception:
                pass
        log.append({"mood": mood, "time": datetime.now().isoformat(timespec="seconds")})
        log = log[-500:]
        with open(MOOD_LOG, "w", encoding="utf-8") as f:
            json.dump(log, f, indent=2)

    # ------------------------------------------------------------------
    def get_current_mood(self) -> str:
        mood = self._current_mood
        msg = MOOD_RESPONSES.get(mood, f"Mood abhi {mood} hai.")
        return json.dumps({"status": "success", "mood": mood,
                           "message": f"Aapka mood abhi '{mood}' lagta hai Shashank ji."})

    def get_mood_history(self) -> str:
        try:
            if not os.path.exists(MOOD_LOG):
                return json.dumps({"status": "success", "message": "Abhi tak koi mood log nahi hai."})
            with open(MOOD_LOG, encoding="utf-8") as f:
                log = json.load(f)
            recent = log[-10:]
            lines = [f"[{e['time'][11:16]}] {e['mood']}" for e in recent]
            return json.dumps({"status": "success", "summary": "Recent moods:\n" + "\n".join(lines)})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    # ------------------------------------------------------------------
    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "get_current_mood",
                    "description": "Get user's current detected mood. Use for 'mood kaisa hai mera'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_mood_history",
                    "description": "Get recent mood history.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {
            "get_current_mood":  self.get_current_mood,
            "get_mood_history":  self.get_mood_history,
        }
