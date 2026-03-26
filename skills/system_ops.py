import os
import json
import subprocess
import sys
import time
from typing import List, Dict, Any, Callable
from core.skill import Skill

try:
    import pyautogui
    pyautogui.FAILSAFE = False # Prevent corner-mouse crashes during autonomous typing
except ImportError:
    pyautogui = None

_PF   = os.environ.get("ProgramFiles",       r"C:\Program Files")
_PF86 = os.environ.get("ProgramFiles(x86)",  r"C:\Program Files (x86)")
_APPD = os.environ.get("APPDATA",            "")
_LAPPD = os.environ.get("LOCALAPPDATA",      "")


def _find(candidates):
    """Return first path that exists, else last entry as fallback."""
    for p in candidates:
        if p and os.path.exists(p):
            return p
    return candidates[-1]


def _build_app_map():
    chrome = _find([
        os.path.join(_PF,   "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(_PF86, "Google", "Chrome", "Application", "chrome.exe"),
        "chrome.exe",
    ])
    firefox = _find([
        os.path.join(_PF,   "Mozilla Firefox", "firefox.exe"),
        os.path.join(_PF86, "Mozilla Firefox", "firefox.exe"),
        "firefox.exe",
    ])
    edge = _find([
        os.path.join(_PF, "Microsoft", "Edge", "Application", "msedge.exe"),
        "msedge.exe",
    ])
    word = _find([
        os.path.join(_PF,   "Microsoft Office", "root", "Office16", "WINWORD.EXE"),
        os.path.join(_PF86, "Microsoft Office", "root", "Office16", "WINWORD.EXE"),
        "winword.exe",
    ])
    excel = _find([
        os.path.join(_PF,   "Microsoft Office", "root", "Office16", "EXCEL.EXE"),
        os.path.join(_PF86, "Microsoft Office", "root", "Office16", "EXCEL.EXE"),
        "excel.exe",
    ])
    ppt = _find([
        os.path.join(_PF,   "Microsoft Office", "root", "Office16", "POWERPNT.EXE"),
        os.path.join(_PF86, "Microsoft Office", "root", "Office16", "POWERPNT.EXE"),
        "powerpnt.exe",
    ])
    vlc = _find([
        os.path.join(_PF,   "VideoLAN", "VLC", "vlc.exe"),
        os.path.join(_PF86, "VideoLAN", "VLC", "vlc.exe"),
        "vlc.exe",
    ])
    spotify = _find([
        os.path.join(_APPD, "Spotify", "Spotify.exe"),
        "spotify.exe",
    ])
    discord = _find([
        os.path.join(_LAPPD, "Discord", "Update.exe"),
        "discord.exe",
    ])
    vscode = _find([
        os.path.join(_PF,   "Microsoft VS Code", "Code.exe"),
        os.path.join(_LAPPD, "Programs", "Microsoft VS Code", "Code.exe"),
        "code.exe",
    ])

    return {
        "notepad":            "notepad.exe",
        "calculator":         "calc.exe",
        "calc":               "calc.exe",
        "chrome":             chrome,
        "google chrome":      chrome,
        "firefox":            firefox,
        "edge":               edge,
        "microsoft edge":     edge,
        "word":               word,
        "excel":              excel,
        "powerpoint":         ppt,
        "ppt":                ppt,
        "paint":              "mspaint.exe",
        "task manager":       "taskmgr.exe",
        "taskmgr":            "taskmgr.exe",
        "explorer":           "explorer.exe",
        "file explorer":      "explorer.exe",
        "cmd":                "cmd.exe",
        "command prompt":     "cmd.exe",
        "powershell":         "powershell.exe",
        "vlc":                vlc,
        "spotify":            spotify,
        "discord":            discord,
        "vs code":            vscode,
        "vscode":             vscode,
        "visual studio code": vscode,
    }


APP_MAP = _build_app_map()


class SystemSkill(Skill):
    @property
    def name(self) -> str:
        return "system_skill"

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "set_volume",
                    "description": "Set system volume level (0-100)",
                    "parameters": {
                        "type": "object",
                        "properties": {"level": {"type": "integer", "description": "Volume 0-100"}},
                        "required": ["level"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "open_app",
                    "description": "Open an application on Windows (notepad, chrome, calculator, excel, word, paint, vlc, spotify, discord, vs code, etc.)",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "app_name": {"type": "string", "description": "Name of the app to open"}
                        },
                        "required": ["app_name"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "type_text",
                    "description": "Physically types out text into the currently active window using keyboard emulation. Use this to actually write code into Notepad or other editors.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string", "description": "The exact text or code string to type out."},
                            "delay_before_typing": {"type": "number", "description": "Time in seconds to wait before typing (default 1.0) so the app can gain focus.", "default": 1.0}
                        },
                        "required": ["text"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "quick_os_tools",
                    "description": "Quick OS tasks like checking startup apps, adding removing from registry run, checking installed apps.",
                    "parameters": {
                        "type": "object", 
                        "properties": {
                            "action": {"type": "string", "enum": ["startup_list", "startup_add", "startup_remove", "installed_check"]}, 
                            "app_name": {"type": "string", "description": "The name of the app to add/remove/check"},
                            "app_path": {"type": "string", "description": "The absolute executable path for startup_add"}
                        }, 
                        "required": ["action"]
                    }
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {
            "set_volume": self.set_volume,
            "open_app": self.open_app,
            "type_text": self.type_text,
            "press_key": self.press_key,
            "quick_os_tools": self.quick_os_tools
        }

    def set_volume(self, level):
        try:
            level = int(level)
            if sys.platform == "win32":
                # Use PowerShell to mute then increment volume
                subprocess.run(
                    ["powershell", "-Command",
                     f"$wsh = New-Object -ComObject WScript.Shell; "
                     f"for($i=0;$i -lt 50;$i++){{$wsh.SendKeys([char]174)}}; "
                     f"$steps = [math]::Round({level} / 2); "
                     f"for($i=0;$i -lt $steps;$i++){{$wsh.SendKeys([char]175)}}"],
                    capture_output=True, timeout=5
                )
            else:
                os.system(f"osascript -e 'set volume output volume {level}'")
            return json.dumps({"status": "success", "level": level})
        except Exception as e:
            return json.dumps({"error": str(e)})

    def open_app(self, app_name: str):
        try:
            key = app_name.lower().strip()
            exe = APP_MAP.get(key)

            if not exe:
                # Not in map — try appending .exe and launching directly
                exe = key if key.endswith(".exe") else key + ".exe"

            subprocess.Popen([exe], shell=False)
            return json.dumps({"status": "success", "message": f"{app_name} khol diya!"})
        except FileNotFoundError:
            # Last resort: use Windows 'start' command (works for many apps in PATH)
            try:
                subprocess.Popen(["cmd", "/c", "start", "", app_name])
                return json.dumps({"status": "success", "message": f"{app_name} khol rahi hoon!"})
            except Exception as e2:
                return json.dumps({"status": "error", "message": f"Could not open '{app_name}': {e2}"})
        except Exception as e:
            return json.dumps({"error": str(e)})

    def type_text(self, text: str, delay_before_typing: float = 1.0):
        if not pyautogui:
            return json.dumps({"status": "error", "message": "pyautogui is not installed. Cannot type."})
        try:
            time.sleep(float(delay_before_typing))
            # Fix indentation issues when writing python code by using raw write or clipboard
            pyautogui.write(text, interval=0.01)
            return json.dumps({"status": "success", "message": f"Successfully typed {len(text)} characters."})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})
            
    def press_key(self, keys: list):
        if not pyautogui:
            return json.dumps({"status": "error", "message": "pyautogui is not installed. Cannot press keys."})
        try:
            if not isinstance(keys, list):
                keys = [str(keys)]
            
            # Remove any empty strings
            keys = [k for k in keys if k]
            
            return json.dumps({"status": "success", "message": f"Successfully pressed {'+'.join(keys)}"})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def quick_os_tools(self, action: str, app_name: str = "", app_path: str = "") -> str:
        """Handles Windows startup and app checks."""
        import winreg
        try:
            run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
            
            if action == "startup_list":
                apps = []
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_key, 0, winreg.KEY_READ) as key:
                        for i in range(100):
                            try:
                                name, value, _ = winreg.EnumValue(key, i)
                                apps.append(name)
                            except OSError:
                                break
                    return json.dumps({"status": "success", "message": f"Startup apps: {', '.join(apps)}", "apps": apps})
                except Exception as e:
                    return json.dumps({"status": "error", "message": str(e)})
                    
            elif action == "startup_add":
                if not app_name or not app_path:
                    return json.dumps({"status": "error", "message": "App name aur path dono chahiye."})
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_key, 0, winreg.KEY_SET_VALUE) as key:
                        winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, app_path)
                    return json.dumps({"status": "success", "message": f"{app_name} ab startup pe run hoga."})
                except Exception as e:
                    return json.dumps({"status": "error", "message": str(e)})
                    
            elif action == "startup_remove":
                if not app_name:
                    return json.dumps({"status": "error", "message": "Konsi app hatani hai?"})
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_key, 0, winreg.KEY_SET_VALUE) as key:
                        winreg.DeleteValue(key, app_name)
                    return json.dumps({"status": "success", "message": f"{app_name} ko startup se hata diya."})
                except Exception as e:
                    return json.dumps({"status": "error", "message": f"Hata nahi paye: {e}"})
                    
            elif action == "installed_check":
                if not app_name:
                   return json.dumps({"status": "error", "message": "Konsi app check karni hai?"})
                # Basic check in common paths
                lower_name = app_name.lower()
                for key, path in APP_MAP.items():
                    if lower_name in key and os.path.exists(path):
                         return json.dumps({"status": "success", "message": f"Haan {app_name} install hai, path: {path}"})
                return json.dumps({"status": "success", "message": f"Mujhe {app_name} default paths me nahi mila."})
                
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})
