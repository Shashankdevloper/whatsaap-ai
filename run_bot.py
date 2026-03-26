"""
=======================================
  HULARA MEADOWS - WhatsApp AI Bot
  Double-click ya terminal me run karo:
  python run_bot.py
=======================================
"""
import subprocess
import os
import sys
import signal
import shutil
import re

stop_requested = False
bot_process = None
BOT_DIR = os.path.dirname(os.path.abspath(__file__))
NODE_PATH = r"C:\Program Files\nodejs\node.exe"


def kill_old_processes():
    """Pehle se chale hue node/chrome processes band karo"""
    print("[*] Purane processes band kar raha hoon...")
    subprocess.call(['taskkill', '/F', '/IM', 'node.exe'],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.call(['taskkill', '/F', '/IM', 'chrome.exe'],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Thoda wait karo ki sab band ho jaye
    import time
    time.sleep(3)
    print("[*] Purane processes band ho gaye!\n")


def start_bot():
    global bot_process, stop_requested
    stop_requested = False

    if bot_process and bot_process.poll() is None:
        print("\n[!] Bot pehle se chal raha hai! Pehle band karo (Option 2)")
        return

    # Purane processes band karo
    kill_old_processes()

    print("=" * 50)
    print("  🚀 HULARA MEADOWS BOT START HO RAHA HAI...")
    print("=" * 50)

    if not os.path.exists(NODE_PATH):
        print(f"\n[ERROR] Node.js nahi mila: {NODE_PATH}")
        print("Pehle Node.js install karo: https://nodejs.org")
        return

    index_file = os.path.join(BOT_DIR, 'index.js')
    if not os.path.exists(index_file):
        print(f"\n[ERROR] index.js nahi mila: {index_file}")
        return

    try:
        while not stop_requested:
            bot_process = subprocess.Popen(
                [NODE_PATH, 'index.js'],
                cwd=BOT_DIR,
            )
            print("\n✅ Bot ON ho gaya! Ye terminal BAND MAT KARNA!")
            print("   Messages ka log yahan dikhega.\n")
            print("-" * 50)

            # Bot chalte raho jab tak band na ho
            return_code = bot_process.wait()
            
            # Agar bot jaanbujhkar stop kiya gaya ho to loop break karo
            if stop_requested or return_code == 0 or return_code == 130:
                break
                
            print(f"\n[!] Bot achanak band ho gaya (Code: {return_code}). 5 second mein auto-restart kar raha hoon...")
            import time
            time.sleep(5)
            # Loop will restart the bot

    except KeyboardInterrupt:
        print("\n\n[*] Ctrl+C dabaya — bot band ho raha hai...")
        stop_bot()
    except Exception as e:
        print(f"\n[ERROR] Bot start nahi hua: {e}")


def stop_bot():
    global bot_process, stop_requested
    stop_requested = True
    if bot_process and bot_process.poll() is None:
        print("\n[*] Bot band kar raha hoon...")
        try:
            subprocess.call(['taskkill', '/F', '/T', '/PID', str(bot_process.pid)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            bot_process = None
            print("[*] Bot band ho gaya! ✅")
        except Exception as e:
            print(f"[ERROR] Band karne mein dikkat: {e}")
    else:
        print("\n[!] Bot chal nahi raha hai abhi.")


def relink_whatsapp():
    stop_bot()
    print("\n[*] Purana WhatsApp Data delete kar raha hoon...")
    auth_dir = os.path.join(BOT_DIR, '.wwebjs_auth')
    if os.path.exists(auth_dir):
        try:
            shutil.rmtree(auth_dir)
            import shutil as sh
            print("✅ Purana Data Delete Ho Gaya!")
            print("   Ab naya QR code paane ke liye 'Option 1' (START Bot) dabayein.")
        except Exception as e:
            print(f"[ERROR] Delete nahi ho paaya: {e}")
            print("   (Shayad folder system ya Chrome ne lock kiya hai, PC restart karke try karein)")
    else:
        print("ℹ️ Koi purana WhatsApp data nahi mila. Naya QR code mil jayega jab aap Bot START karenge.")


def change_owner_number():
    print("\n📱 NAYA OWNER NUMBER YAHAN DALEIN")
    print("   Is number par Khushi bot Customer Leads (Booking Summary) forward karegi.")
    print("   Country code zaroor lagayein. (ex: 919876543210)")
    new_num = input("👉 Enter New Number: ").strip()
    
    # Clean string to get only digits
    new_num = "".join(filter(str.isdigit, new_num))
    if len(new_num) < 10:
        print("[!] Invalid number. Kam se kam 10 digits hone chahiye.")
        return

    full_id = f"{new_num}@c.us"
    env_file = os.path.join(BOT_DIR, '.env')
    
    lines = []
    if os.path.exists(env_file):
        with open(env_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
    found = False
    for i in range(len(lines)):
        if lines[i].startswith("OWNER_NUMBER="):
            lines[i] = f'OWNER_NUMBER="{full_id}"\n'
            found = True
            break
            
    if not found:
        lines.append(f'\nOWNER_NUMBER="{full_id}"\n')
        
    try:
        os.makedirs(os.path.dirname(env_file), exist_ok=True)
        with open(env_file, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f"\n✅ Owner Number successfully changed to: {full_id}")
        print("   (Bot ko naya number pick karne ke liye aapko STOP karke wapas START karna padega)")
    except Exception as e:
        print(f"\n[ERROR] Number save nahi hua: {e}")

def main_menu():
    os.system('cls' if os.name == 'nt' else 'clear')
    print()
    print("*" * 50)
    print("   🏡 HULARA MEADOWS — WhatsApp AI Bot")
    print("   ════════════════════════════════════")
    print("   Khushi Bot Control Panel")
    print("*" * 50)

    while True:
        print("\n📋 Options:")
        print("   1) ▶️  Bot START karo")
        print("   2) ⏹️  Bot STOP karo")
        print("   3) 🔄  WhatsApp Relink Karo (Purana QR Hatao)")
        print("   4) 📱  Owner Ka Number Badlo (For Leads)")
        print("   5) 🚪  Exit")

        try:
            choice = input("\n👉 Choice daalo (1-5): ").strip()

            if choice == '1':
                start_bot()
            elif choice == '2':
                stop_bot()
            elif choice == '3':
                relink_whatsapp()
            elif choice == '4':
                change_owner_number()
            elif choice == '5':
                stop_bot()
                print("\n👋 Bye! Hulara Meadows Bot band ho gaya.\n")
                sys.exit(0)
            else:
                print("[!] Galat choice — sirf 1 se 5 ke beech mein daalo")
        except KeyboardInterrupt:
            stop_bot()
            print("\n👋 Bye!\n")
            sys.exit(0)


if __name__ == "__main__":
    main_menu()
