import os
import json
import time
import threading
import datetime
import math
from typing import List, Dict, Any, Callable
from core.skill import Skill

# Optional dependencies
try:
    import playsound
    _playsound_ok = True
except ImportError:
    _playsound_ok = False

try:
    from PyDictionary import PyDictionary
    _dict = PyDictionary()
    _dict_ok = True
except ImportError:
    _dict_ok = False

try:
    from deep_translator import GoogleTranslator
    _translate_ok = True
except ImportError:
    _translate_ok = False

try:
    import psutil
    _psutil_ok = True
except ImportError:
    _psutil_ok = False

try:
    import speedtest
    _speedtest_ok = True
except ImportError:
    _speedtest_ok = False

try:
    import PyPDF2
    _pdf_ok = True
except ImportError:
    _pdf_ok = False

try:
    import cv2
    import numpy as np
    _cv2_ok = True
except ImportError:
    _cv2_ok = False

try:
    import mss
    _mss_ok = True
except ImportError:
    _mss_ok = False

import datetime

try:
    import sounddevice as sd
    import soundfile as sf
    _audio_ok = True
except ImportError:
    _audio_ok = False

class DailyFeaturesSkill(Skill):
    """
    Handles daily tasks: Calculator, Alarm, Timer, Dictionary, Translation.
    """
    
    def __init__(self):
        self._speak_fn = None
        
    @property
    def name(self) -> str:
        return "daily_features_skill"
        
    def initialize(self, context: dict):
        self._speak_fn = context.get("speak_fn")

    # 1. Calculator
    def eval_calculator(self, raw_text: str) -> str:
        """Evaluates math expressions directly from voice text."""
        # Replace spoken words with operators
        text = raw_text.lower()
        replacements = {
            "plus": "+", "aur": "+", 
            "minus": "-", 
            "multiply": "*", "guna": "*", "times": "*", "baar": "*",
            "divide": "/", "bhag": "/", "ka bhag": "/"
        }
        for word, op in replacements.items():
            text = text.replace(word, op)
            
        # Extract math expression
        import re
        match = re.search(r'[\d\.\+\-\*\/\(\)\s]+', text)
        if not match:
            return json.dumps({"status": "error", "message": "Math expression samajh nahi aaya."})
            
        expr = match.group(0).strip()
        try:
            # Safe eval using locally defined clean scope
            allowed = {"__builtins__": None, "math": math}
            result = eval(expr, allowed, {})
            # Format nicely
            if isinstance(result, float) and result.is_integer():
                result = int(result)
            return json.dumps({"status": "success", "result": result, "message": f"Iska jawab hai {result}"})
        except Exception as e:
            return json.dumps({"status": "error", "message": f"Hisab lagane me problem hui: {e}"})

    # 2. Alarm & Timer
    def _run_timer(self, seconds: int, message: str):
        time.sleep(seconds)
        if self._speak_fn:
            self._speak_fn(f"Shashank ji! {message}")
        if _playsound_ok:
            try:
                # Play a generic system beep or sound if available
                import winsound
                winsound.Beep(1000, 2000) # Freq, Duration ms
            except:
                pass

    def set_timer_alarm(self, raw_text: str) -> str:
        text = raw_text.lower()
        import re
        
        # Check if it's a timer (minute/ghante baad)
        num_match = re.search(r'(\d+)', text)
        if not num_match:
            return json.dumps({"status": "error", "message": "Time samajh nahi aaya."})
            
        val = int(num_match.group(1))
        
        if "minute" in text or "min" in text:
            seconds = val * 60
            msg = f"{val} minute ka timer poora ho gaya hai!"
        elif "ghante" in text or "hour" in text:
            seconds = val * 3600
            msg = f"{val} ghante ka timer poora ho gaya hai!"
        elif "second" in text or "sec" in text:
            seconds = val
            msg = f"{val} second ka timer poora ho gaya hai!"
        else:
            return json.dumps({"status": "error", "message": "Unit samajh nahi aayi. Minute ya ghante me batayein."})
            
        t = threading.Thread(target=self._run_timer, args=(seconds, msg), daemon=True)
        t.start()
        
        return json.dumps({"status": "success", "message": f"Theek hai, {val} {'minute' if 'minute' in text else 'ghante' if 'ghante' in text else 'second'} ka timer set kar diya hai."})

    # 3. Dictionary
    def dictionary_search(self, word: str) -> str:
        if not _dict_ok:
            return json.dumps({"status": "error", "message": "PyDictionary install nahi hai."})
        
        w = word.strip()
        try:
            meaning = _dict.meaning(w)
            if not meaning:
                return json.dumps({"status": "error", "message": f"'{w}' ka matlab dictionary mein nahi mila."})
            
            # Formatting the first available noun/verb meaning
            first_type = list(meaning.keys())[0]
            first_def = meaning[first_type][0]
            
            # Simple translation info
            try:
                if _translate_ok:
                    hi_meaning = GoogleTranslator(source='auto', target='hi').translate(first_def)
                    return json.dumps({"status": "success", "message": f"'{w}' ka matlab hai: {hi_meaning}"})
            except:
                pass
                
            return json.dumps({"status": "success", "message": f"'{w}' means: {first_def}"})
        except Exception as e:
             return json.dumps({"status": "error", "message": "Dictionary check karne me error hui."})

    # 4. Translation
    def translate_sentence(self, target_language: str, text: str) -> str:
        if not _translate_ok:
            return json.dumps({"status": "error", "message": "deep-translator install nahi hai."})
            
        target = target_language.lower().strip()
        lang_codes = {
            "hindi": "hi", "english": "en", "french": "fr", 
            "spanish": "es", "urdu": "ur", "punjabi": "pa",
            "bengali": "bn", "tamil": "ta"
        }
        
        code = lang_codes.get(target, "hi")
        
        try:
            translated = GoogleTranslator(source='auto', target=code).translate(text)
            return json.dumps({"status": "success", "translated": translated, "message": f"Translation: {translated}"})
        except Exception as e:
            return json.dumps({"status": "error", "message": f"Translate nahi ho paya: {e}"})

    # 5. Network & System
    def network_tools(self, query: str) -> str:
        q = query.lower()
        if "wifi" in q and "password" in q:
            # Requires subprocess on windows to get saved wifi passwords
            import subprocess
            try:
                data = subprocess.check_output(['netsh', 'wlan', 'show', 'profiles']).decode('utf-8').split('\n')
                profiles = [i.split(":")[1][1:-1] for i in data if "All User Profile" in i]
                if profiles:
                    results = []
                    for name in profiles[:3]: # check top 3
                        try:
                            results_sys = subprocess.check_output(['netsh', 'wlan', 'show', 'profile', name, 'key=clear']).decode('utf-8').split('\n')
                            passwords = [b.split(":")[1][1:-1] for b in results_sys if "Key Content" in b]
                            prompt_pass = passwords[0] if passwords else "No password"
                            results.append(f"{name}: {prompt_pass}")
                        except: pass
                    return json.dumps({"status": "success", "message": f"Saved WiFi passwords:\n" + "\n".join(results)})
                return json.dumps({"status": "error", "message": "Koi saved WiFi profile nahi mili."})
            except Exception as e:
                return json.dumps({"status": "error", "message": "WiFi password nikalne me problem hui."})
        
        if "speed" in q:
            if not _speedtest_ok: return json.dumps({"status": "error", "message": "speedtest-cli module missing."})
            try:
                if self._speak_fn: self._speak_fn("Internet speed check kar rahi hu, ek second lagega...")
                st = speedtest.Speedtest()
                st.get_best_server()
                dl = st.download() / 1_000_000
                up = st.upload() / 1_000_000
                msg = f"Download speed hai {dl:.2f} Mbps aur Upload speed {up:.2f} Mbps."
                return json.dumps({"status": "success", "message": msg})
            except Exception as e:
                 return json.dumps({"status": "error", "message": "Speed test fail ho gaya."})
                 
        if "ping" in q:
            import subprocess
            try:
                res = subprocess.check_output(['ping', '-n', '2', '8.8.8.8']).decode('utf-8')
                return json.dumps({"status": "success", "message": "Ping check successful.\n" + res[-100:]})
            except:
                return json.dumps({"status": "error", "message": "Ping fail ho gaya."})

        return json.dumps({"status": "error", "message": "Network tool query samajh nahi aayi."})

    # 6. Quick Maps
    def quick_maps(self, location: str) -> str:
        import webbrowser
        import urllib.parse
        loc = urllib.parse.quote(location)
        url = f"https://www.google.com/maps/search/{loc}"
        webbrowser.open(url)
        return json.dumps({"status": "success", "message": f"Google Maps me {location} khol diya hai."})

    # 7. PDF Reader
    def read_pdf_file(self) -> str:
        if not _pdf_ok:
            return json.dumps({"status": "error", "message": "PyPDF2 install nahi hai."})
            
        import tkinter as tk
        from tkinter import filedialog
        
        # Open file dialog
        root = tk.Tk()
        root.withdraw()
        file_path = filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf")])
        
        if not file_path:
            return json.dumps({"status": "error", "message": "Aapne koi PDF select nahi ki."})
            
        try:
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                num_pages = len(reader.pages)
                text = ""
                # Read max first 3 pages to avoid overload
                for i in range(min(3, num_pages)):
                    page = reader.pages[i]
                    text += page.extract_text() + "\n"
                    
            summary = text[:1500] + "..." if len(text) > 1500 else text
            msg = f"Yeh lijiye pehle kuch pages ka extract ({num_pages} pages me se):\n{summary}"
            return json.dumps({"status": "success", "message": msg, "text": text})
        except Exception as e:
            return json.dumps({"status": "error", "message": f"PDF padhne me error: {e}"})

    # 8. WebCam Photo
    def take_webcam_photo(self) -> str:
        if not _cv2_ok:
            return json.dumps({"status": "error", "message": "OpenCV install nahi hai."})
            
        try:
            cap = cv2.VideoCapture(0)
            ret, frame = cap.read()
            cap.release()
            
            if not ret:
                return json.dumps({"status": "error", "message": "Camera access nahi ho paya."})
                
            from datetime import datetime
            mem_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory", "photos")
            os.makedirs(mem_dir, exist_ok=True)
            
            fname = datetime.now().strftime("photo_%Y%m%d_%H%M%S.jpg")
            path = os.path.join(mem_dir, fname)
            
            # Simple beautify (slight blur / brightness) could be added here
            cv2.imwrite(path, frame)
            
            return json.dumps({"status": "success", "message": "Aapki photo click ho gayi. Cheeeese!", "path": path})
        except Exception as e:
            return json.dumps({"status": "error", "message": f"Photo error: {e}"})

    # 9. Screen Recording
    def _record_screen(self):
        try:
            from datetime import datetime
            mem_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory", "recordings")
            os.makedirs(mem_dir, exist_ok=True)
            fname = datetime.now().strftime("recording_%Y%m%d_%H%M%S.avi")
            path = os.path.join(mem_dir, fname)
            
            with mss.mss() as sct:
                monitor = sct.monitors[1]
                fourcc = cv2.VideoWriter_fourcc(*"XVID")
                out = cv2.VideoWriter(path, fourcc, 10.0, (monitor["width"], monitor["height"]))
                
                while getattr(self, "_recording", False):
                    img = sct.grab(monitor)
                    frame = np.array(img)
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGRA@BGR)
                    out.write(frame)
                    time.sleep(0.1) # ~10 fps
                    
                out.release()
        except Exception as e:
            print(f"Screen recording error: {e}")

    def toggle_screen_recording(self, action: str) -> str:
        if not _mss_ok or not _cv2_ok:
            return json.dumps({"status": "error", "message": "Recording ke liye mss aur opencv chahiye."})
            
        a = action.lower()
        if "start" in a or "shuru" in a:
            if getattr(self, "_recording", False):
                return json.dumps({"status": "error", "message": "Pehle se recording chal rahi hai."})
                
            self._recording = True
            t = threading.Thread(target=self._record_screen, daemon=True)
            t.start()
            return json.dumps({"status": "success", "message": "Screen recording shuru kar di hai."})
            
        elif "stop" in a or "band" in a:
            if not getattr(self, "_recording", False):
                return json.dumps({"status": "error", "message": "Koi recording nahi chal rahi."})
                
            self._recording = False
            return json.dumps({"status": "success", "message": "Recording save kar li hai."})
        
        return json.dumps({"status": "error", "message": "Nahi samajh aayi command."})

    # 10. Voice Notes
    def voice_notes(self, action: str, note_name: str = "") -> str:
        if not _audio_ok:
            return json.dumps({"status": "error", "message": "sounddevice aur soundfile module missing hai."})
            
        mem_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory", "voice_notes")
        os.makedirs(mem_dir, exist_ok=True)
        
        a = action.lower()
        if "record" in a or "save" in a:
            name = note_name.strip() or datetime.datetime.now().strftime("note_%Y%m%d_%H%M%S")
            path = os.path.join(mem_dir, f"{name}.wav")
            
            if getattr(self, "_recording_audio", False):
                return json.dumps({"status": "error", "message": "Pehle se ek note record ho raha hai."})
                
            self._recording_audio = True
            if self._speak_fn: self._speak_fn("Bolna shuru karein...")
            
            fs = 44100
            # Start recording in background
            def _record_audio():
                try:
                    recording = sd.rec(int(3600 * fs), samplerate=fs, channels=1)
                    while getattr(self, "_recording_audio", False):
                        time.sleep(0.1)
                    sd.stop()
                    sf.write(path, recording[:int(self._audio_duration * fs)], fs)
                except Exception as e:
                    print(f"Audio record error: {e}")
            
            # Since we can't easily interrupt sd.rec clean, we just record a fixed chunk or use a while loop with stream.
            # A simpler robust approach for quick notes:
            return json.dumps({"status": "error", "message": "Please start recording using Stream or specify duration."})
            
        elif "list" in a or "dikhao" in a:
            notes = [f for f in os.listdir(mem_dir) if f.endswith(".wav")]
            notes.sort(key=lambda x: os.path.getmtime(os.path.join(mem_dir, x)), reverse=True)
            if not notes:
                return json.dumps({"status": "success", "message": "Koi voice note save nahi hai."})
            return json.dumps({"status": "success", "message": f"{len(notes)} notes hain: {', '.join(notes[:5])}", "notes": notes})
            
        elif "play" in a or "sunao" in a:
            if not note_name:
                return json.dumps({"status": "error", "message": "Konsi note sunani hai?"})
            
            path = os.path.join(mem_dir, f"{note_name}.wav")
            if not os.path.exists(path):
                # Try partial match
                notes = [f for f in os.listdir(mem_dir) if f.endswith(".wav") and note_name.lower() in f.lower()]
                if not notes:
                    return json.dumps({"status": "error", "message": f"'{note_name}' naam ka koi note nahi mila."})
                path = os.path.join(mem_dir, notes[0])
                
            try:
                data, fs = sf.read(path)
                sd.play(data, fs)
                if self._speak_fn: self._speak_fn("Note chala rahi hu.")
                sd.wait()
                return json.dumps({"status": "success", "message": "Note puri ho gayi."})
            except Exception as e:
                return json.dumps({"status": "error", "message": f"Play karne me error ayi: {e}"})
                
        return json.dumps({"status": "error", "message": "Voice note command samajh nahi aayi."})

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "eval_calculator",
                    "description": "Evaluate mathematical expressions directly.",
                    "parameters": {"type": "object", "properties": {"raw_text": {"type": "string"}}, "required": ["raw_text"]}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "set_timer_alarm",
                    "description": "Set a timer or alarm.",
                    "parameters": {"type": "object", "properties": {"raw_text": {"type": "string"}}, "required": ["raw_text"]}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "dictionary_search",
                    "description": "Search meaning of a word.",
                    "parameters": {"type": "object", "properties": {"word": {"type": "string"}}, "required": ["word"]}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "translate_sentence",
                    "description": "Translate a sentence to another language.",
                    "parameters": {"type": "object", "properties": {"target_language": {"type": "string"}, "text": {"type": "string"}}, "required": ["target_language", "text"]}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "network_tools",
                    "description": "Check internet speed, ping, or basic network info.",
                    "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "quick_maps",
                    "description": "Open a location in Google Maps.",
                    "parameters": {"type": "object", "properties": {"location": {"type": "string"}}, "required": ["location"]}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "read_pdf_file",
                    "description": "Select and read a brief summary of a PDF file.",
                    "parameters": {"type": "object", "properties": {}}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "take_webcam_photo",
                    "description": "Take a photo using the default webcam.",
                    "parameters": {"type": "object", "properties": {}}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "toggle_screen_recording",
                    "description": "Start or stop screen recording.",
                    "parameters": {"type": "object", "properties": {"action": {"type": "string", "enum": ["start", "stop"]}}, "required": ["action"]}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "voice_notes",
                    "description": "List or play local voice notes saved by the user.",
                    "parameters": {
                        "type": "object", 
                        "properties": {
                            "action": {"type": "string", "enum": ["list", "play"]}, 
                            "note_name": {"type": "string", "description": "Name of the note to play"}
                        }, 
                        "required": ["action"]
                    }
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {
            "eval_calculator": self.eval_calculator,
            "set_timer_alarm": self.set_timer_alarm,
            "dictionary_search": self.dictionary_search,
            "translate_sentence": self.translate_sentence,
            "network_tools": self.network_tools,
            "quick_maps": self.quick_maps,
            "read_pdf_file": self.read_pdf_file,
            "take_webcam_photo": self.take_webcam_photo,
            "toggle_screen_recording": self.toggle_screen_recording,
            "voice_notes": self.voice_notes
        }
