"""
skills/copilot_skill.py
GitHub Copilot + VS Code integration via pyautogui.
"""
import os
import sys
import json
import time
import subprocess
from typing import List, Dict, Any, Callable
from core.skill import Skill

try:
    import pyautogui
    pyautogui.FAILSAFE = False
    _pag_ok = True
except ImportError:
    pyautogui = None
    _pag_ok = False

try:
    import pygetwindow as gw
    _gw_ok = True
except ImportError:
    gw = None
    _gw_ok = False

# VS Code paths to try
_VSCODE_PATHS = [
    r"C:\Users\Shashank\AppData\Local\Programs\Microsoft VS Code\Code.exe",
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Microsoft VS Code", "Code.exe"),
    os.path.join(os.environ.get("ProgramFiles", ""), "Microsoft VS Code", "Code.exe"),
]


def _find_vscode_exe() -> str | None:
    for p in _VSCODE_PATHS:
        if p and os.path.exists(p):
            return p
    return None


def _focus_vscode(open_if_missing: bool = True) -> bool:
    """Bring VS Code window to foreground. Optionally launch it if not running."""
    if _gw_ok:
        try:
            windows = gw.getWindowsWithTitle("Visual Studio Code")
            if windows:
                w = windows[0]
                if w.isMinimized:
                    w.restore()
                w.activate()
                time.sleep(0.6)
                return True
        except Exception:
            pass

    if open_if_missing:
        exe = _find_vscode_exe()
        if exe:
            subprocess.Popen([exe])
            time.sleep(3.5)
            return True
        try:
            subprocess.Popen(["code", "--new-window"])
            time.sleep(3.5)
            return True
        except FileNotFoundError:
            pass

    return False


class CopilotSkill(Skill):

    @property
    def name(self) -> str:
        return "copilot_skill"

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "ask_copilot",
                    "description": "Ask GitHub Copilot a coding question via VS Code chat panel (Ctrl+Alt+I). "
                                   "Use when user says 'copilot se poocho' or 'ask copilot'.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "question": {
                                "type": "string",
                                "description": "The question or task to send to Copilot chat."
                            }
                        },
                        "required": ["question"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "copilot_write_code",
                    "description": "Use Copilot inline to write code in the active VS Code editor (Ctrl+I). "
                                   "Use when user says 'copilot ko code likho' or 'write code with copilot'.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "task": {
                                "type": "string",
                                "description": "Description of the code to write."
                            }
                        },
                        "required": ["task"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "open_vscode",
                    "description": "Open Visual Studio Code.",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "type_in_active_window",
                    "description": "Type text into the currently active window (browser, notepad, etc.).",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string", "description": "Text to type."}
                        },
                        "required": ["text"]
                    }
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {
            "ask_copilot":          self.ask_copilot,
            "copilot_write_code":   self.copilot_write_code,
            "open_vscode":          self.open_vscode,
            "type_in_active_window": self.type_in_active_window,
        }

    # ------------------------------------------------------------------
    def open_vscode(self) -> str:
        if not _pag_ok:
            return json.dumps({"status": "error", "message": "pyautogui not installed"})
        ok = _focus_vscode(open_if_missing=True)
        if ok:
            return json.dumps({"status": "success", "message": "VS Code opened."})
        return json.dumps({"status": "error", "message": "Could not open VS Code."})

    def ask_copilot(self, question: str) -> str:
        if not _pag_ok:
            return json.dumps({"status": "error", "message": "pyautogui not installed"})
        try:
            if not _focus_vscode():
                return json.dumps({"status": "error", "message": "Could not open VS Code."})

            time.sleep(0.8)
            # Open Copilot Chat panel
            pyautogui.hotkey("ctrl", "alt", "i")
            time.sleep(1.5)

            # Type question
            pyautogui.typewrite(question, interval=0.04)
            pyautogui.press("enter")

            # Wait for Copilot response
            wait = float(os.environ.get("COPILOT_WAIT", "4"))
            time.sleep(wait)

            return json.dumps({
                "status": "success",
                "message": f"Question sent to Copilot: '{question}'. Check VS Code for the answer."
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def copilot_write_code(self, task: str) -> str:
        if not _pag_ok:
            return json.dumps({"status": "error", "message": "pyautogui not installed"})
        try:
            if not _focus_vscode():
                return json.dumps({"status": "error", "message": "Could not open VS Code."})

            time.sleep(0.8)
            # Inline Copilot: Ctrl+I
            pyautogui.hotkey("ctrl", "i")
            time.sleep(1.0)

            pyautogui.typewrite(task, interval=0.04)
            pyautogui.press("enter")
            time.sleep(3.5)

            # Accept suggestion with Tab
            pyautogui.press("tab")

            return json.dumps({
                "status": "success",
                "message": f"Copilot inline write triggered for: '{task}'"
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def type_in_active_window(self, text: str) -> str:
        if not _pag_ok:
            return json.dumps({"status": "error", "message": "pyautogui not installed"})
        try:
            time.sleep(0.4)
            pyautogui.typewrite(text, interval=0.04)
            return json.dumps({"status": "success", "message": f"Typed {len(text)} characters."})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})
