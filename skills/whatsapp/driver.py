from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
import os

class WhatsAppDriver:
    _instance = None
    _driver = None

    @classmethod
    def get_driver(cls):
        # Check if existing driver is valid
        if cls._driver is not None:
            try:
                # This will raise an exception if the window is closed/crashed
                _ = cls._driver.current_url
            except Exception:
                print("Driver found but unresponsive. cleanup...")
                try:
                    cls._driver.quit()
                except Exception:
                    pass
                cls._driver = None
                
        if cls._driver is None:
            cls._driver = cls._init_driver()
        return cls._driver

    @staticmethod
    def _init_driver():
        print("Initializing Chrome Driver for WhatsApp Web...")
        # Add cleanup for hung drivers locking the profile
        try:
            import psutil
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    name = proc.info.get('name', '').lower()
                    cmdline = proc.info.get('cmdline', [])
                    if cmdline is None:
                        cmdline = []
                    # Kill orphaned chromedriver and chrome instances using this specific profile
                    if 'chromedriver' in name or ('chrome' in name and any('KhushiWhatsAppProfile' in str(arg) for arg in cmdline)):
                        proc.kill()
                except Exception:
                    pass
        except Exception:
            pass

        try:
            options = Options()
            # Run without headless to allow scanning QR
            # Use a dedicated profile directory for Khushi so WhatsApp stays logged in 
            # and doesn't conflict with the user's regular Chrome browser.
            user_data_dir = os.path.join(os.path.expanduser('~'), 'AppData', 'Local', 'KhushiWhatsAppProfile')
            os.makedirs(user_data_dir, exist_ok=True)
            options.add_argument(f"--user-data-dir={user_data_dir}")
            options.add_argument("--profile-directory=Default")
            
            # Using webdriver-manager to auto-download correct chromedriver
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=options)
            driver.maximize_window()
            return driver
        except Exception as e:
            print(f"Failed to initialize Chrome: {e}")
            raise e
