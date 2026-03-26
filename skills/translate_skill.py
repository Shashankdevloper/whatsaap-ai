"""
skills/translate_skill.py
Text translation using deep-translator (Google Translate backend).
"""
import json
from typing import List, Dict, Any, Callable
from core.skill import Skill

try:
    from deep_translator import GoogleTranslator
    _translator_ok = True
except ImportError:
    _translator_ok = False

LANG_MAP = {
    "hindi": "hi", "english": "en", "french": "fr", "german": "de",
    "spanish": "es", "japanese": "ja", "chinese": "zh-CN", "arabic": "ar",
    "urdu": "ur", "punjabi": "pa", "bengali": "bn", "tamil": "ta",
    "telugu": "te", "marathi": "mr", "gujarati": "gu",
}


class TranslateSkill(Skill):

    @property
    def name(self) -> str:
        return "translate_skill"

    def translate_text(self, text: str, target_language: str = "hindi",
                       source_language: str = "auto") -> str:
        if not _translator_ok:
            return json.dumps({"status": "error",
                               "message": "deep-translator install nahi hai. "
                                          "Run: pip install deep-translator"})
        try:
            target = LANG_MAP.get(target_language.lower(), target_language.lower())
            source = "auto" if source_language == "auto" else \
                     LANG_MAP.get(source_language.lower(), source_language.lower())

            translated = GoogleTranslator(source=source, target=target).translate(text)
            return json.dumps({
                "status": "success",
                "original": text,
                "translated": translated,
                "target_language": target_language,
                "message": f"Translation: {translated}",
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "translate_text",
                    "description": (
                        "Translate text to another language. "
                        "Use for 'good morning ko hindi mein batao', "
                        "'translate this to english'."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string",
                                     "description": "Text to translate"},
                            "target_language": {"type": "string",
                                                "description": "Target language (default: hindi)"},
                            "source_language": {"type": "string",
                                                "description": "Source language (default: auto)"}
                        },
                        "required": ["text"]
                    }
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {"translate_text": self.translate_text}
