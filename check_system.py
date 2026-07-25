"""
System Compatibility Check
Ye script check karega ke sab kuch installed hai ya nahi
"""

import sys
import platform

print("=" * 55)
print("SYSTEM COMPATIBILITY CHECK")
print("=" * 55)

# 1. Python version
print(f"\n1. Python Version: {sys.version}")
print(f"   Python Path: {sys.executable}")

# 2. Windows version  
print(f"\n2. Operating System:")
print(f"   OS: {platform.system()}")
print(f"   Version: {platform.version()}")
print(f"   Release: {platform.release()}")
print(f"   Architecture: {platform.machine()}")

# 3. Required packages check
print(f"\n3. Required Packages Check:")
print("-" * 55)

packages = {
    "pywin32": "Windows API (win32api)",
    "pyautogui": "Simple mouse/keyboard automation",
    "pynput": "Advanced mouse/keyboard control",
    "opencv-python": "Image recognition (cv2)",
    "selenium": "Browser automation (current)",
    "customtkinter": "UI framework",
    "yt_dlp": "Video downloader",
    "PIL": "Image processing (Pillow)",
}

for pkg, description in packages.items():
    try:
        if pkg == "pywin32":
            import win32api
            version = "Installed"
        elif pkg == "pyautogui":
            import pyautogui
            version = pyautogui.__version__
        elif pkg == "pynput":
            import pynput
            version = pynput.__version__
        elif pkg == "opencv-python":
            import cv2
            version = cv2.__version__
        elif pkg == "selenium":
            import selenium
            version = selenium.__version__
        elif pkg == "customtkinter":
            import customtkinter
            version = customtkinter.__version__
        elif pkg == "yt_dlp":
            import yt_dlp
            version = yt_dlp.__version__ if hasattr(yt_dlp, '__version__') else "Installed"
        elif pkg == "PIL":
            from PIL import Image
            version = Image.__version__
        
        print(f"   ✅ {pkg:20} - {version:15} - {description}")
    except ImportError:
        print(f"   ❌ {pkg:20} - NOT INSTALLED    - {description}")

print("\n" + "=" * 55)
print("TEST WIN32API:")
print("=" * 55)

try:
    import win32api
    import win32con
    
    # Get current mouse position
    x, y = win32api.GetCursorPos()
    print(f"\n✅ win32api working!")
    print(f"   Current mouse position: ({x}, {y})")
    
    # Get screen size
    screen_x = win32api.GetSystemMetrics(0)
    screen_y = win32api.GetSystemMetrics(1)
    print(f"   Screen size: {screen_x}x{screen_y}")
    
except ImportError:
    print("\n❌ win32api NOT installed!")
    print("   Install with: pip install pywin32")
except Exception as e:
    print(f"\n⚠️  win32api error: {e}")

print("\n" + "=" * 55)
print("TEST COMPLETE!")
print("=" * 55)