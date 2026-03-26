import os
import sys
import json
from datetime import datetime
from typing import List, Dict, Any, Callable
from core.skill import Skill

try:
    import pyautogui
    _pag_ok = True
except ImportError:
    pyautogui = None
    _pag_ok = False


class ScreenshotSkill(Skill):

    def __init__(self):
        self.screenshot_dir = os.path.join(os.path.expanduser("~"), "Desktop", "Khushi_Screenshots")
        os.makedirs(self.screenshot_dir, exist_ok=True)

    @property
    def name(self) -> str:
        return "screenshot_skill"

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "take_screenshot",
                    "description": "Take a screenshot of the entire screen and save it.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "filename": {
                                "type": "string",
                                "description": "Optional filename (without extension)."
                            }
                        },
                        "required": []
                    }
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {"take_screenshot": self.take_screenshot}

    def take_screenshot(self, filename: str = None) -> str:
        try:
            if not filename:
                filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            if not filename.endswith(".png"):
                filename += ".png"

            filepath = os.path.join(self.screenshot_dir, filename)

            if sys.platform == "win32" and _pag_ok:
                img = pyautogui.screenshot()
                img.save(filepath)
            elif sys.platform == "darwin":
                result = os.system(f"screencapture -x '{filepath}'")
                if result != 0:
                    raise RuntimeError("screencapture failed")
            else:
                # Linux fallback
                os.system(f"scrot '{filepath}'")

            if os.path.exists(filepath):
                return json.dumps({"status": "success", "path": filepath,
                                   "message": f"Screenshot saved to {filepath}"})
            else:
                return json.dumps({"status": "error", "message": "Screenshot file not created."})

        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})
