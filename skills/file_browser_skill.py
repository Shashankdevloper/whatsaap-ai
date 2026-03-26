"""
File Browser Skill
Khushi se kaho: "Shashank folder kholo" ya "files dikhao"
"""
import os
import subprocess
import json
import winreg

SHASHANK_DIR = r"C:\prosnal"

def get_downloads_path():
    """Returns the default downloads path for Windows"""
    try:
        sub_key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders"
        downloads_guid = "{374DE290-123F-4565-9164-39C4925E467B}"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub_key) as key:
            location = winreg.QueryValueEx(key, downloads_guid)[0]
        return location
    except Exception:
        return os.path.join(os.path.expanduser('~'), 'Downloads')


def open_shashank_folder(**kwargs):
    """C:/prosnal folder Explorer mein kholo"""
    try:
        subprocess.Popen(f'explorer "{SHASHANK_DIR}"')
        return json.dumps({"response": "Shashank folder khol diya!"})
    except Exception as e:
        return json.dumps({"response": f"Folder nahi khula: {e}"})


def list_shashank_files(**kwargs):
    """C:/prosnal folder ki files list karo"""
    try:
        if not os.path.exists(SHASHANK_DIR):
            return json.dumps({"response": "Shashank folder nahi mila"})

        files = []
        for item in os.listdir(SHASHANK_DIR):
            full_path = os.path.join(SHASHANK_DIR, item)
            item_type = "folder" if os.path.isdir(full_path) else "file"
            files.append({"name": item, "type": item_type})

        if not files:
            return json.dumps({"response": "Folder khali hai"})

        names = [f["name"] for f in files[:10]]
        response = f"Shashank folder mein {len(files)} items hain: {', '.join(names)}"
        if len(files) > 10:
            response += f" aur {len(files) - 10} aur..."

        return json.dumps({"response": response, "files": files})
    except Exception as e:
        return json.dumps({"response": f"Error: {e}"})


def list_downloads_folder(**kwargs):
    """Downloads folder ki files list karo"""
    try:
        downloads_dir = get_downloads_path()
        if not os.path.exists(downloads_dir):
            return json.dumps({"response": "Downloads folder nahi mila"})

        files = []
        # Sort by modification time (newest first)
        items = os.listdir(downloads_dir)
        items_with_time = []
        for item in items:
            full_path = os.path.join(downloads_dir, item)
            items_with_time.append((item, full_path, os.path.getmtime(full_path)))
        
        items_with_time.sort(key=lambda x: x[2], reverse=True)

        for item, full_path, _ in items_with_time:
            item_type = "folder" if os.path.isdir(full_path) else "file"
            files.append({"name": item, "type": item_type})

        if not files:
            return json.dumps({"response": "Downloads folder khali hai"})

        names = [f["name"] for f in files[:10]]
        response = f"Downloads folder mein {len(files)} items hain. Latest files hain: {', '.join(names)}"
        if len(files) > 10:
            response += f" aur {len(files) - 10} aur..."

        return json.dumps({"response": response, "files": files})
    except Exception as e:
        return json.dumps({"response": f"Error: {e}"})


def open_file_by_name(filename: str = "", **kwargs):
    """Koi specific file kholo Shashank ya Downloads folder se"""
    try:
        if not filename:
            return json.dumps({"response": "Konsi file kholni hai?"})

        downloads_dir = get_downloads_path()
        for root, dirs, files in os.walk(downloads_dir):
            for f in files:
                if filename.lower() in f.lower():
                    full_path = os.path.join(root, f)
                    os.startfile(full_path)
                    return json.dumps({"response": f"Downloads se {f} khol diya!"})

        for root, dirs, files in os.walk(SHASHANK_DIR):
            for f in files:
                if filename.lower() in f.lower():
                    full_path = os.path.join(root, f)
                    os.startfile(full_path)
                    return json.dumps({"response": f"{f} khol diya!"})

        return json.dumps({"response": f"{filename} nahi mila Shashank ya Downloads folder mein"})
    except Exception as e:
        return json.dumps({"response": f"File nahi khuli: {e}"})

def search_local_files(filename: str) -> str:
    """Search for a file on Desktop, Downloads, and Documents, then open folder."""
    import os
    import subprocess
    target = filename.lower()
    search_dirs = [
        os.path.join(os.path.expanduser('~'), 'Desktop'),
        os.path.join(os.path.expanduser('~'), 'Downloads'),
        os.path.join(os.path.expanduser('~'), 'Documents'),
        SHASHANK_DIR
    ]
    
    found_paths = []
    
    # Simple fast search first
    for sdir in search_dirs:
        if not os.path.exists(sdir): continue
        for root, dirs, files in os.walk(sdir):
            for f in files:
                if target in f.lower():
                    found_paths.append(os.path.join(root, f))
                    
    if not found_paths:
        return json.dumps({"status": "error", "message": f"'{filename}' naam ki koi file nahi mili."})
        
    # Open the folder containing the first match and highlight the file
    best_match = found_paths[0]
    try:
        subprocess.Popen(f'explorer /select,"{best_match}"')
        
        msg = f"'{os.path.basename(best_match)}' mil gayi aur khol di hai."
        if len(found_paths) > 1:
            msg += f" Aisi {len(found_paths)} files mili thi."
            
        return json.dumps({"status": "success", "message": msg, "path": best_match})
    except Exception as e:
        return json.dumps({"status": "error", "message": f"File mil gayi par khuli nahi: {e}"})

# Skill registration
SKILL_METADATA = {
    "open_shashank_folder": {
        "function": open_shashank_folder,
        "description": "Shashank ka prosnal folder Windows Explorer mein kholta hai",
        "triggers": ["shashank folder", "folder kholo", "mera folder", "prosnal folder"],
    },
    "list_shashank_files": {
        "function": list_shashank_files,
        "description": "Shashank folder ki saari files aur folders list karta hai",
        "triggers": ["files dikhao", "files list", "kya kya hai", "folder mein kya hai", "meri files"],
    },
    "open_file": {
        "function": open_file_by_name,
        "description": "Shashank folder se koi specific file open karta hai naam se",
        "triggers": ["file kholo", "open karo", "chalao"],
        "parameters": {
            "filename": {"type": "string", "description": "File ka naam jo kholna hai"}
        },
    },
    "list_downloads": {
        "function": list_downloads_folder,
        "description": "User ke Downloads folder ki files list karta hai",
        "triggers": ["downloads dikhao", "download folder", "downloads mein kya hai", "meri downloads"],
    },
    "search_local_files": {
        "function": search_local_files,
        "description": "Search user directories for a specific filename and open its location.",
        "parameters": {
            "filename": {"type": "string", "description": "The file name to search for"}
        }
    }
}
