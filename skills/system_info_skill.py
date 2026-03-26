"""
skills/system_info_skill.py
Battery, RAM, CPU, network info using psutil.
"""
import json
import os
import subprocess
from typing import List, Dict, Any, Callable
from core.skill import Skill

try:
    import psutil
    _psutil_ok = True
except ImportError:
    _psutil_ok = False


class SystemInfoSkill(Skill):

    @property
    def name(self) -> str:
        return "system_info_skill"

    def get_battery(self) -> str:
        if not _psutil_ok:
            return json.dumps({"status": "error", "message": "psutil not installed."})
        try:
            bat = psutil.sensors_battery()
            if bat is None:
                return json.dumps({"status": "success",
                                   "message": "Battery nahi mili — shayad desktop hai."})
            plugged = "charging" if bat.power_plugged else "not charging"
            pct = int(bat.percent)
            return json.dumps({"status": "success",
                               "message": f"Battery {pct}% hai, {plugged}.",
                               "percent": pct, "plugged": bat.power_plugged})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def get_ram(self) -> str:
        if not _psutil_ok:
            return json.dumps({"status": "error", "message": "psutil not installed."})
        try:
            mem = psutil.virtual_memory()
            used_gb = round(mem.used / (1024 ** 3), 1)
            total_gb = round(mem.total / (1024 ** 3), 1)
            pct = mem.percent
            return json.dumps({"status": "success",
                               "message": f"RAM: {used_gb}GB / {total_gb}GB use ho rahi hai ({pct}%)."})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def get_cpu(self) -> str:
        if not _psutil_ok:
            return json.dumps({"status": "error", "message": "psutil not installed."})
        try:
            cpu = psutil.cpu_percent(interval=1)
            cores = psutil.cpu_count()
            return json.dumps({"status": "success",
                               "message": f"CPU {cpu}% use ho rahi hai, {cores} cores hain."})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def get_disk(self) -> str:
        if not _psutil_ok:
            return json.dumps({"status": "error", "message": "psutil not installed."})
        try:
            disk = psutil.disk_usage("C:\\")
            free_gb = round(disk.free / (1024 ** 3), 1)
            total_gb = round(disk.total / (1024 ** 3), 1)
            return json.dumps({"status": "success",
                               "message": f"C drive: {free_gb}GB free / {total_gb}GB total."})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def get_network(self) -> str:
        try:
            import socket
            hostname = socket.gethostname()
            ip = socket.gethostbyname(hostname)
            return json.dumps({"status": "success",
                               "message": f"IP address: {ip}, hostname: {hostname}."})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def open_google_maps(self, location: str) -> str:
        try:
            import urllib.parse
            import webbrowser
            query = urllib.parse.quote(location)
            url = f"https://www.google.com/maps/search/{query}"
            webbrowser.open(url)
            return json.dumps({"status": "success",
                               "message": f"Maps pe {location} dhundh rahi hoon!"})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def google_search(self, query: str) -> str:
        try:
            import urllib.parse
            import webbrowser
            url = f"https://www.google.com/search?q={urllib.parse.quote(query)}"
            webbrowser.open(url)
            return json.dumps({"status": "success",
                               "message": f"Google pe '{query}' search kar rahi hoon!"})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "get_battery",
                    "description": "Check battery percentage. 'battery kitni hai', 'charging hai kya'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_ram",
                    "description": "Check RAM usage. 'RAM kitni use ho rahi hai'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_cpu",
                    "description": "Check CPU usage.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_disk",
                    "description": "Check disk space. 'disk space kitni hai'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_network",
                    "description": "Check IP address and network info.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "open_google_maps",
                    "description": "Open Google Maps for a location. 'maps pe X dhundo', 'X kahan hai'.",
                    "parameters": {
                        "type": "object",
                        "properties": {"location": {"type": "string"}},
                        "required": ["location"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "google_search",
                    "description": "Search Google in browser. 'google karo X', 'search karo X'.",
                    "parameters": {
                        "type": "object",
                        "properties": {"query": {"type": "string"}},
                        "required": ["query"]
                    }
                }
            },
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {
            "get_battery":      self.get_battery,
            "get_ram":          self.get_ram,
            "get_cpu":          self.get_cpu,
            "get_disk":         self.get_disk,
            "get_network":      self.get_network,
            "open_google_maps": self.open_google_maps,
            "google_search":    self.google_search,
        }
