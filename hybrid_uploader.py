"""
Hybrid Facebook Uploader V8.0 - COMPLETE HUMAN NAVIGATION
Chrome Extension + Win32 Mouse + Win32 Keyboard

NEW FLOW:
1. Open Facebook
2. Human warmup
3. Click profile → Switch to page
4. Page profile loads
5. Scroll sidebar → Click Meta Business Suite
6. New tab opens → Auto-switch
7. Click smart post button (icon-based)
8. Attach video → Wait for upload
9. Type description
10. Multi-step publish (Reel: Next→Next→Share)
11. Wait publishing → Dismiss boost popup
12. Done!
"""

import os
import time
import random
import traceback
import psutil
import ctypes
import ctypes.wintypes
import math
import win32api
import win32con
import win32gui
import pyperclip

import undetected_chromedriver as uc

from fb_helper.element_bridge import ElementBridge


# ═══════════════════════════════════════════════════════
# WIN32 STRUCTURES
# ═══════════════════════════════════════════════════════

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_ulong),
        ("_input", _INPUT_UNION),
    ]


# ═══════════════════════════════════════════════════════
# CONSTANTS
# ═══════════════════════════════════════════════════════

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_ABSOLUTE = 0x8000
KEYEVENTF_KEYUP = 0x0002

SCREEN_W = ctypes.windll.user32.GetSystemMetrics(0)
SCREEN_H = ctypes.windll.user32.GetSystemMetrics(1)

CHROME_PADDING = {
    'top': 90,
    'bottom': 30,
    'left': 15,
    'right': 15,
}


# ═══════════════════════════════════════════════════════
# WIN32 MOUSE (Chrome-Aware with Bezier)
# ═══════════════════════════════════════════════════════

class Win32Mouse:
    """
    Hardware-level mouse with:
    - Bezier curve movement
    - Chrome boundary safety
    - Natural speed profile
    - Overshoot + correction
    - Mouse wheel scroll (undetected)
    """

    def __init__(self):
        self.user32 = ctypes.windll.user32
        self._last_x, self._last_y = self._get_pos()
        self.chrome_hwnd = None
        self._chrome_rect = None
        self._rect_cache_time = 0

    def set_chrome(self, hwnd):
        self.chrome_hwnd = hwnd

    def _get_pos(self):
        pt = ctypes.wintypes.POINT()
        self.user32.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y

    def _get_chrome_rect(self, refresh=False):
        if not self.chrome_hwnd:
            return None

        now = time.time()
        if (not refresh and self._chrome_rect and
                now - self._rect_cache_time < 2.0):
            return self._chrome_rect

        try:
            rect = win32gui.GetWindowRect(
                self.chrome_hwnd
            )
            self._chrome_rect = rect
            self._rect_cache_time = now
            return rect
        except Exception:
            return None

    def _ensure_focused(self):
        if not self.chrome_hwnd:
            return
        try:
            if win32gui.IsIconic(self.chrome_hwnd):
                win32gui.ShowWindow(
                    self.chrome_hwnd,
                    win32con.SW_RESTORE
                )
                time.sleep(0.3)

            fg = win32gui.GetForegroundWindow()
            if fg != self.chrome_hwnd:
                try:
                    win32gui.SetForegroundWindow(
                        self.chrome_hwnd
                    )
                    time.sleep(0.15)
                except Exception:
                    pass
        except Exception:
            pass

    def _clamp(self, x, y):
        """Keep mouse inside Chrome window"""
        rect = self._get_chrome_rect()

        if not rect:
            safe_x = max(10, min(x, SCREEN_W - 10))
            safe_y = max(10, min(y, SCREEN_H - 50))
            return safe_x, safe_y

        left, top, right, bottom = rect

        if (right - left) < 200 or (bottom - top) < 200:
            safe_x = max(10, min(x, SCREEN_W - 10))
            safe_y = max(10, min(y, SCREEN_H - 50))
            return safe_x, safe_y

        min_x = left + CHROME_PADDING['left']
        max_x = right - CHROME_PADDING['right']
        min_y = top + CHROME_PADDING['top']
        max_y = bottom - CHROME_PADDING['bottom']

        return (
            int(max(min_x, min(x, max_x))),
            int(max(min_y, min(y, max_y)))
        )

    def _to_absolute(self, x, y):
        return (
            int(x * 65535 / SCREEN_W),
            int(y * 65535 / SCREEN_H)
        )

    def _send_mouse(self, dx, dy, flags, data=0):
        extra = ctypes.c_ulong(0)
        ii_ = _INPUT_UNION()
        ii_.mi = MOUSEINPUT(
            dx, dy, data, flags,
            0, ctypes.pointer(extra)
        )
        x = INPUT(INPUT_MOUSE, ii_)
        self.user32.SendInput(
            1, ctypes.pointer(x), ctypes.sizeof(x)
        )

    def _bezier(self, start, end, n=50):
        """Cubic bezier curve for natural mouse movement"""
        x1, y1 = start
        x2, y2 = end
        dist = math.sqrt((x2-x1)**2 + (y2-y1)**2)
        dist = max(dist, 1)

        o1 = random.randint(
            int(dist * 0.05), int(dist * 0.2)
        )
        o2 = random.randint(
            int(dist * 0.05), int(dist * 0.2)
        )
        a1 = random.uniform(0, 2 * math.pi)
        a2 = random.uniform(0, 2 * math.pi)

        cx1 = x1 + o1 * math.cos(a1)
        cy1 = y1 + o1 * math.sin(a1)
        cx2 = x2 + o2 * math.cos(a2)
        cy2 = y2 + o2 * math.sin(a2)

        pts = []
        for i in range(n + 1):
            t = i / n
            x = (
                (1-t)**3 * x1 +
                3*(1-t)**2 * t * cx1 +
                3*(1-t) * t**2 * cx2 +
                t**3 * x2
            )
            y = (
                (1-t)**3 * y1 +
                3*(1-t)**2 * t * cy1 +
                3*(1-t) * t**2 * cy2 +
                t**3 * y2
            )
            pts.append((int(x), int(y)))
        return pts

    def _speed_profile(self, n):
        """Human-like speed: slow start, fast middle, slow end"""
        delays = []
        for i in range(n):
            t = i / n
            if t < 0.2:
                s = 0.3 + t * 3.5
            elif t > 0.8:
                s = 0.3 + (1 - t) * 3.5
            else:
                s = 1.0 + random.uniform(-0.2, 0.2)
            s += random.uniform(-0.05, 0.05)
            delays.append(1.0 / max(0.1, s * 100))
        return delays

    def move_to(self, x, y, duration=None):
        """Move mouse to (x, y) with human curve"""
        self._ensure_focused()
        x, y = self._clamp(x, y)

        self._last_x, self._last_y = self._get_pos()
        start = (self._last_x, self._last_y)
        end = (int(x), int(y))

        dist = math.sqrt(
            (x - self._last_x)**2 +
            (y - self._last_y)**2
        )

        if duration is None:
            speed = random.uniform(600, 1100)
            duration = max(0.08, min(dist / speed, 1.2))

        # 30% chance of overshoot + correction
        if dist > 80 and random.random() < 0.3:
            angle = math.atan2(
                y - self._last_y,
                x - self._last_x
            )
            ov = random.uniform(2, 5)
            ox = int(x + ov * math.cos(angle))
            oy = int(y + ov * math.sin(angle))
            ox, oy = self._clamp(ox, oy)

            self._trace(
                start, (ox, oy), duration * 0.9
            )
            time.sleep(random.uniform(0.02, 0.05))
            self._trace((ox, oy), end, duration * 0.1)
        else:
            self._trace(start, end, duration)

        self._last_x, self._last_y = x, y

    def _trace(self, start, end, duration):
        dist = math.sqrt(
            (end[0] - start[0])**2 +
            (end[1] - start[1])**2
        )
        n = max(8, min(60, int(dist / 6)))
        pts = self._bezier(start, end, n)
        delays = self._speed_profile(n)

        total = sum(delays)
        scale = duration / total if total > 0 else 1

        for i, (px, py) in enumerate(pts):
            px += random.randint(-1, 1)
            py += random.randint(-1, 1)
            px, py = self._clamp(px, py)

            ax, ay = self._to_absolute(px, py)
            self._send_mouse(
                ax, ay,
                MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
            )
            d = max(0.001, delays[i] * scale)
            time.sleep(d)

    def click(self, x=None, y=None, button="left"):
        """Click at (x, y) or current position"""
        if x is not None and y is not None:
            x += random.randint(-2, 2)
            y += random.randint(-2, 2)
            self.move_to(x, y)

        self._ensure_focused()
        time.sleep(random.uniform(0.04, 0.12))

        if button == "left":
            df = MOUSEEVENTF_LEFTDOWN
            uf = MOUSEEVENTF_LEFTUP
        else:
            df = MOUSEEVENTF_RIGHTDOWN
            uf = MOUSEEVENTF_RIGHTUP

        self._send_mouse(0, 0, df)
        time.sleep(random.uniform(0.05, 0.14))
        self._send_mouse(0, 0, uf)
        time.sleep(random.uniform(0.08, 0.25))

    def scroll(self, direction="down", amount=3):
        """
        Scroll at current mouse position
        Mouse should be over scrollable area
        """
        self._ensure_focused()

        steps = random.randint(2, 5)
        per = amount // max(steps, 1)

        for _ in range(steps):
            val = (per + random.randint(-1, 1)) * 120
            if direction == "down":
                val = -abs(val)
            else:
                val = abs(val)
            self._send_mouse(
                0, 0, MOUSEEVENTF_WHEEL, val
            )
            time.sleep(random.uniform(0.04, 0.12))

    def scroll_at(
        self, x, y,
        direction="down",
        amount=3
    ):
        """
        Move to (x, y) first, then scroll
        Ensures scroll happens at right area
        """
        self.move_to(x, y)
        time.sleep(random.uniform(0.1, 0.3))
        self.scroll(direction, amount)

    def scroll_in_area(
        self,
        direction="down",
        amount=3,
        area="center"
    ):
        """
        Scroll in specific Chrome area
        area: 'center', 'left_sidebar', 'right_sidebar', 'feed'
        """
        rect = self._get_chrome_rect()
        if not rect:
            self.scroll(direction, amount)
            return

        left, top, right, bottom = rect

        if area == "left_sidebar":
            # Left sidebar - first 25% of width
            target_x = random.randint(
                left + 50,
                left + (right - left) // 4
            )
            target_y = random.randint(
                top + 200,
                bottom - 200
            )
        elif area == "right_sidebar":
            target_x = random.randint(
                right - (right - left) // 4,
                right - 50
            )
            target_y = random.randint(
                top + 200,
                bottom - 200
            )
        elif area == "feed":
            # Center feed area
            target_x = random.randint(
                left + (right - left) // 3,
                left + 2 * (right - left) // 3
            )
            target_y = random.randint(
                top + (bottom - top) // 3,
                top + 2 * (bottom - top) // 3
            )
        else:  # center
            target_x = (left + right) // 2
            target_y = (top + bottom) // 2

        self.scroll_at(
            target_x, target_y,
            direction, amount
        )

    def micro_move(self):
        """Small mouse movement (fidgeting)"""
        x, y = self._get_pos()
        dx = random.randint(-8, 8)
        dy = random.randint(-8, 8)
        new_x, new_y = self._clamp(x + dx, y + dy)
        self.move_to(
            new_x, new_y,
            duration=random.uniform(0.1, 0.3)
        )

    def random_area_move(self):
        """Move to random spot in Chrome"""
        rect = self._get_chrome_rect()
        if not rect:
            return

        left, top, right, bottom = rect

        target_x = random.randint(
            left + 100, right - 100
        )
        target_y = random.randint(
            top + 150, bottom - 100
        )

        self.move_to(
            target_x, target_y,
            duration=random.uniform(0.3, 0.9)
        )
        # ═══════════════════════════════════════════════════════
# WIN32 KEYBOARD (Human-like Typing)
# ═══════════════════════════════════════════════════════

class Win32Keyboard:
    """
    Hardware-level keyboard with:
    - Human WPM (50-80)
    - Typo simulation + corrections
    - Punctuation pauses
    - Shift + special chars
    - Hotkey combinations
    """

    VK = {
        'a':0x41,'b':0x42,'c':0x43,'d':0x44,'e':0x45,
        'f':0x46,'g':0x47,'h':0x48,'i':0x49,'j':0x4A,
        'k':0x4B,'l':0x4C,'m':0x4D,'n':0x4E,'o':0x4F,
        'p':0x50,'q':0x51,'r':0x52,'s':0x53,'t':0x54,
        'u':0x55,'v':0x56,'w':0x57,'x':0x58,'y':0x59,
        'z':0x5A,'0':0x30,'1':0x31,'2':0x32,'3':0x33,
        '4':0x34,'5':0x35,'6':0x36,'7':0x37,'8':0x38,
        '9':0x39,' ':0x20,'\n':0x0D,'\t':0x09,
        '.':0xBE,',':0xBC,'-':0xBD,';':0xBA,
        'backspace':0x08,'enter':0x0D,'shift':0x10,
        'ctrl':0x11,'alt':0x12,'tab':0x09,
        'escape':0x1B,'delete':0x2E,
        'left':0x25,'right':0x27,
        'up':0x26,'down':0x28,
        'pgup':0x21,'pgdn':0x22,
        'home':0x24,'end':0x23,
    }

    SHIFT_CHARS = {
        '!':'1','@':'2','#':'3','$':'4','%':'5',
        '^':'6','&':'7','*':'8','(':'9',')':'0',
        '_':'-','+':'=','{':'[','}':']','|':'\\',
        ':':';','"':"'",'<':',','>':'.','?':'/',
        '~':'`',
    }

    NEARBY = {
        'a':['s','q','w','z'],'b':['v','n','g','h'],
        'c':['x','v','d','f'],'d':['s','f','e','r'],
        'e':['w','r','d','s'],'f':['d','g','r','t'],
        'g':['f','h','t','y'],'h':['g','j','y','u'],
        'i':['u','o','k','j'],'j':['h','k','u','i'],
        'k':['j','l','i','o'],'l':['k','o','p'],
        'm':['n','k','j'],   'n':['b','m','h','j'],
        'o':['i','p','k','l'],'p':['o','l'],
        'q':['w','a'],       'r':['e','t','f','d'],
        's':['a','d','w','e'],'t':['r','y','g','f'],
        'u':['y','i','h','j'],'v':['c','b','f','g'],
        'w':['q','e','a','s'],'x':['z','c','s','d'],
        'y':['t','u','g','h'],'z':['a','x','s'],
    }

    def __init__(self):
        self.user32 = ctypes.windll.user32
        self.wpm = random.randint(50, 80)
        self.base_delay = 60.0 / (self.wpm * 5)
        self.typo_rate = random.uniform(0.02, 0.04)

    def _send_key(self, vk, key_up=False):
        extra = ctypes.c_ulong(0)
        ii_ = _INPUT_UNION()
        ii_.ki = KEYBDINPUT(
            vk, 0,
            KEYEVENTF_KEYUP if key_up else 0,
            0, ctypes.pointer(extra)
        )
        x = INPUT(INPUT_KEYBOARD, ii_)
        self.user32.SendInput(
            1, ctypes.pointer(x), ctypes.sizeof(x)
        )

    def _press(self, vk):
        self._send_key(vk, False)
        time.sleep(random.uniform(0.03, 0.09))
        self._send_key(vk, True)

    def _press_shift(self, vk):
        shift = self.VK['shift']
        self._send_key(shift, False)
        time.sleep(random.uniform(0.02, 0.05))
        self._send_key(vk, False)
        time.sleep(random.uniform(0.03, 0.08))
        self._send_key(vk, True)
        time.sleep(random.uniform(0.02, 0.05))
        self._send_key(shift, True)

    def _char_delay(self):
        d = self.base_delay * random.uniform(0.7, 1.6)
        if random.random() < 0.04:
            d += random.uniform(0.15, 0.6)
        return max(0.02, d)

    def _type_char(self, ch):
        needs_shift = (
            ch.isupper() or ch in self.SHIFT_CHARS
        )
        base = self.SHIFT_CHARS.get(ch, ch.lower())

        if base in self.VK:
            vk = self.VK[base]
        else:
            vk = win32api.VkKeyScan(ch) & 0xFF
            if vk == 0xFF:
                return
            needs_shift = needs_shift or (
                (win32api.VkKeyScan(ch) >> 8) & 1
            )

        if needs_shift:
            self._press_shift(vk)
        else:
            self._press(vk)

    def type_text(self, text, make_typos=True):
        """Type text human-like with optional typos"""
        i = 0
        while i < len(text):
            ch = text[i]

            if (make_typos and
                    random.random() < self.typo_rate and
                    ch.isalpha() and
                    ch.lower() in self.NEARBY):
                # Type wrong key
                wrong = random.choice(
                    self.NEARBY[ch.lower()]
                )
                self._type_char(wrong)
                time.sleep(self._char_delay())
                # Realize mistake pause
                time.sleep(random.uniform(0.1, 0.4))
                # Backspace
                self._press(self.VK['backspace'])
                time.sleep(random.uniform(0.05, 0.12))
                # Type correct
                self._type_char(ch)
            else:
                self._type_char(ch)

            time.sleep(self._char_delay())

            # Extra pause after spaces
            if ch == ' ':
                time.sleep(random.uniform(0.04, 0.18))
            # Longer pause after punctuation
            if ch in '.,!?;:':
                time.sleep(random.uniform(0.1, 0.3))

            i += 1

    def hotkey(self, *keys):
        """Press key combination (e.g., 'ctrl', 'l')"""
        vks = []
        for k in keys:
            kl = k.lower()
            if kl in self.VK:
                vks.append(self.VK[kl])

        for vk in vks:
            self._send_key(vk, False)
            time.sleep(random.uniform(0.02, 0.04))

        time.sleep(random.uniform(0.04, 0.08))

        for vk in reversed(vks):
            self._send_key(vk, True)
            time.sleep(random.uniform(0.02, 0.04))

    def press_enter(self):
        time.sleep(random.uniform(0.08, 0.2))
        self._press(self.VK['enter'])
        time.sleep(random.uniform(0.08, 0.18))

    def press_escape(self):
        self._press(self.VK['escape'])
        time.sleep(random.uniform(0.08, 0.18))

    def press_key(self, key_name):
        """Press single key by name"""
        kl = key_name.lower()
        if kl in self.VK:
            self._press(self.VK[kl])
            time.sleep(random.uniform(0.05, 0.15))

    def select_all(self):
        self.hotkey('ctrl', 'a')
        time.sleep(random.uniform(0.05, 0.12))

    def paste(self):
        self.hotkey('ctrl', 'v')
        time.sleep(random.uniform(0.1, 0.25))

    def address_bar(self):
        """Focus Chrome address bar (Ctrl+L)"""
        self.hotkey('ctrl', 'l')
        time.sleep(random.uniform(0.25, 0.5))


# ═══════════════════════════════════════════════════════
# WIN32 WINDOW CONTROLLER
# ═══════════════════════════════════════════════════════

class Win32Window:
    """
    Windows window management:
    - Find windows by title/class
    - Find Chrome specifically
    - Focus/minimize/maximize
    - Wait for windows to appear
    """

    def find_window(
        self, title_contains=None, class_name=None
    ):
        """Find first matching window"""
        found = [None]

        def cb(hwnd, _):
            if not win32gui.IsWindowVisible(hwnd):
                return True
            title = win32gui.GetWindowText(hwnd)
            cls = win32gui.GetClassName(hwnd)

            t_ok = (
                title_contains is None or
                title_contains.lower() in title.lower()
            )
            c_ok = (
                class_name is None or
                class_name.lower() in cls.lower()
            )

            if t_ok and c_ok and title:
                found[0] = hwnd
                return False
            return True

        win32gui.EnumWindows(cb, None)
        return found[0]

    def find_chrome(self):
        """Find largest visible Chrome window"""
        hwnds = []

        def cb(hwnd, _):
            if not win32gui.IsWindowVisible(hwnd):
                return True
            if win32gui.IsIconic(hwnd):
                return True
            cls = win32gui.GetClassName(hwnd)
            title = win32gui.GetWindowText(hwnd)
            if ('chrome' in cls.lower() and
                    title and len(title) > 2):
                try:
                    rect = win32gui.GetWindowRect(hwnd)
                    area = (
                        (rect[2] - rect[0]) *
                        (rect[3] - rect[1])
                    )
                    hwnds.append((hwnd, area))
                except Exception:
                    pass
            return True

        win32gui.EnumWindows(cb, None)

        if not hwnds:
            return None

        # Return largest (main Chrome window)
        hwnds.sort(key=lambda x: x[1], reverse=True)
        return hwnds[0][0]

    def focus(self, hwnd):
        """Bring window to foreground"""
        if not hwnd:
            return False
        try:
            if win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(
                    hwnd, win32con.SW_RESTORE
                )
                time.sleep(0.3)

            try:
                # Alt key trick to bypass focus restrictions
                ctypes.windll.user32.keybd_event(
                    0x12, 0, 0, 0
                )
                win32gui.SetForegroundWindow(hwnd)
                ctypes.windll.user32.keybd_event(
                    0x12, 0, KEYEVENTF_KEYUP, 0
                )
            except Exception:
                pass

            time.sleep(0.15)
            return True
        except Exception:
            return False

    def is_focused(self, hwnd):
        try:
            return (
                win32gui.GetForegroundWindow() == hwnd
            )
        except Exception:
            return False

    def is_minimized(self, hwnd):
        try:
            return win32gui.IsIconic(hwnd)
        except Exception:
            return False

    def ensure_focused(self, hwnd):
        """Restore + focus if needed"""
        if not hwnd:
            return False
        try:
            if self.is_minimized(hwnd):
                win32gui.ShowWindow(
                    hwnd, win32con.SW_RESTORE
                )
                time.sleep(0.3)
            if not self.is_focused(hwnd):
                self.focus(hwnd)
                time.sleep(0.2)
            return True
        except Exception:
            return False

    def maximize(self, hwnd):
        if not hwnd:
            return
        win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
        time.sleep(random.uniform(0.3, 0.6))

    def get_rect(self, hwnd):
        try:
            return win32gui.GetWindowRect(hwnd)
        except Exception:
            return None

    def get_size(self, hwnd):
        """Get window (width, height)"""
        rect = self.get_rect(hwnd)
        if not rect:
            return None
        return (
            rect[2] - rect[0],
            rect[3] - rect[1]
        )

    def wait_for(
        self, title_contains,
        timeout=20, interval=0.5
    ):
        """Wait for window with title to appear"""
        start = time.time()
        while time.time() - start < timeout:
            hwnd = self.find_window(title_contains)
            if hwnd:
                return hwnd
            time.sleep(interval)
        return None
        # ═══════════════════════════════════════════════════════
# HUMAN BEHAVIOR (Warmup + Sidebar Scroll)
# ═══════════════════════════════════════════════════════

class HumanBehavior:
    """
    Human-like behaviors:
    - Warmup scrolling with mouse movement
    - Thinking pauses
    - Pre-action fidgeting
    - Sidebar scroll to find elements
    - Reading pauses
    """

    def __init__(self, mouse, keyboard, window=None):
        self.mouse = mouse
        self.keyboard = keyboard
        self.window = window
        self.chrome_hwnd = None

    def set_chrome(self, hwnd):
        self.chrome_hwnd = hwnd

    def reading_pause(self, words=50):
        """Simulate reading time based on word count"""
        wpm = random.uniform(150, 280)
        t = (words / wpm) * 60
        t *= random.uniform(0.6, 1.3)
        time.sleep(max(0.3, min(t, 6.0)))

    def warmup_scroll(self, driver, duration):
        """
        Feed warmup with mouse movement
        - Scroll feed with mouse over content
        - Random position changes
        - Reading pauses
        - Micro fidgeting
        """
        print(
            f"    [HUMAN] 👻 Warmup: {duration}s"
        )

        if self.window and self.chrome_hwnd:
            self.window.ensure_focused(self.chrome_hwnd)

        end = time.time() + duration
        action_count = 0

        while time.time() < end:
            remaining = end - time.time()
            if remaining < 1.5:
                break

            if self.window and self.chrome_hwnd:
                if not self.window.is_focused(
                    self.chrome_hwnd
                ):
                    self.window.ensure_focused(
                        self.chrome_hwnd
                    )

            action_count += 1

            action = random.choices(
                [
                    'scroll_with_move',
                    'pause_with_move',
                    'random_move',
                    'micro_move',
                    'scroll_up_with_move',
                    'read',
                ],
                weights=[40, 15, 15, 10, 10, 10]
            )[0]

            try:
                if action == 'scroll_with_move':
                    # Scroll in feed area
                    self.mouse.scroll_in_area(
                        'down', 3, 'feed'
                    )
                    time.sleep(
                        random.uniform(1.5, 3.5)
                    )

                elif action == 'pause_with_move':
                    self.mouse.random_area_move()
                    time.sleep(
                        random.uniform(1.0, 3.0)
                    )

                elif action == 'random_move':
                    self.mouse.random_area_move()
                    time.sleep(
                        random.uniform(0.5, 1.5)
                    )

                elif action == 'micro_move':
                    self.mouse.micro_move()
                    time.sleep(
                        random.uniform(0.3, 0.8)
                    )

                elif action == 'scroll_up_with_move':
                    self.mouse.scroll_in_area(
                        'up', 2, 'feed'
                    )
                    time.sleep(
                        random.uniform(0.8, 2.0)
                    )

                elif action == 'read':
                    if random.random() < 0.5:
                        self.mouse.micro_move()
                    self.reading_pause(
                        random.randint(30, 150)
                    )
            except Exception:
                time.sleep(1)

        print(
            f"    [HUMAN] ✅ Warmup done! "
            f"({action_count} actions)"
        )

    def scroll_sidebar_to_find(
        self,
        bridge,
        target_name,
        max_scrolls=8,
        scroll_amount=3
    ):
        """
        Scroll left sidebar to find target element
        Used for finding Meta Business Suite link

        Returns:
            True if element found, False if not
        """
        print(
            f"    [HUMAN] 🔍 Scrolling sidebar "
            f"to find: {target_name}"
        )

        # First check if already visible
        result = bridge.find_element(
            target_name, timeout=3
        )
        if result.get('found'):
            print(
                "    [HUMAN] ✅ Already visible"
            )
            return True

        # Scroll sidebar step by step
        for i in range(max_scrolls):
            print(
                f"    [HUMAN] Scroll "
                f"{i+1}/{max_scrolls}..."
            )

            # Scroll down in left sidebar area
            self.mouse.scroll_in_area(
                'down',
                scroll_amount,
                'left_sidebar'
            )

            # Natural pause after scroll
            time.sleep(random.uniform(0.8, 1.5))

            # Check if element now visible
            result = bridge.find_element(
                target_name, timeout=2
            )
            if result.get('found'):
                print(
                    f"    [HUMAN] ✅ Found after "
                    f"{i+1} scrolls"
                )
                return True

        print("    [HUMAN] ❌ Not found in sidebar")
        return False

    def think_pause(self, min_s=1.5, max_s=4.0):
        """Thinking pause with optional mouse move"""
        t = random.uniform(min_s, max_s)
        print(f"    [HUMAN] 🤔 Thinking: {t:.1f}s")

        if t > 2.0 and random.random() < 0.4:
            time.sleep(t / 2)
            try:
                self.mouse.micro_move()
            except Exception:
                pass
            time.sleep(t / 2)
        else:
            time.sleep(t)

    def pre_action_fidget(self):
        """Small movements before important action"""
        moves = random.randint(1, 2)
        for _ in range(moves):
            self.mouse.micro_move()
            time.sleep(random.uniform(0.1, 0.3))


# ═══════════════════════════════════════════════════════
# MAIN UPLOADER V8.0
# ═══════════════════════════════════════════════════════

class HybridFacebookUploader:
    """
    V8.0 - Complete Human Navigation Flow

    New Features:
    - Profile switch via dropdown
    - Page profile navigation
    - Sidebar scroll to find BS link
    - New tab auto-switch
    - Multi-step composer (Reel: 3 steps)
    - Publishing overlay wait
    - Boost popup dismiss
    """

    _bridge = None
    _bridge_started = False

    # ═══════════════════════════════════════════════════
    # BRIDGE INITIALIZATION (Class-level)
    # ═══════════════════════════════════════════════════

    @classmethod
    def init_bridge(cls, port=8765):
        """Initialize WebSocket bridge (once per app)"""
        if not cls._bridge:
            cls._bridge = ElementBridge()
            cls._bridge.start(port=port)
            cls._bridge_started = True
            print("[UPLOADER] Bridge initialized")
        return cls._bridge

    @classmethod
    def get_bridge(cls):
        return cls._bridge

    # ═══════════════════════════════════════════════════
    # CONSTRUCTOR
    # ═══════════════════════════════════════════════════

    def __init__(self, chrome_user_data_dir=None):
        if (not chrome_user_data_dir or
                not str(chrome_user_data_dir).strip()):
            raise RuntimeError(
                "[-] ERROR: No Chrome User Data path!"
            )

        if not HybridFacebookUploader._bridge:
            HybridFacebookUploader.init_bridge()

        self.bridge = HybridFacebookUploader._bridge

        # Parse profile path
        raw = chrome_user_data_dir.strip()
        self.profile_directory = None
        self.user_data_dir = raw

        if os.path.exists(raw):
            base = os.path.basename(
                os.path.normpath(raw)
            )
            parent = os.path.dirname(
                os.path.normpath(raw)
            )
            if (base.lower().startswith("profile") or
                    base.lower() == "default"):
                self.user_data_dir = parent
                self.profile_directory = base

        # Initialize components
        self.driver = None
        self._ui_log = print

        self.window = Win32Window()
        self.mouse = Win32Mouse()
        self.keyboard = Win32Keyboard()
        self.behavior = HumanBehavior(
            self.mouse, self.keyboard, self.window
        )

        self.chrome_hwnd = None
        self._upload_start = None

    # ═══════════════════════════════════════════════════
    # LOGGING
    # ═══════════════════════════════════════════════════

    def log(self, msg, ui_log=None):
        """Log to console + UI + file"""
        ts = time.strftime("[%H:%M:%S]")
        full = f"{ts} {msg}"

        fn = ui_log or self._ui_log
        try:
            fn(full)
        except Exception:
            print(full)

        try:
            log_path = os.path.join(
                os.path.dirname(__file__),
                "uploader_debug.log"
            )
            with open(
                log_path, "a", encoding="utf-8"
            ) as f:
                f.write(full + "\n")
        except Exception:
            pass

    def _log(self, msg):
        self.log(msg, self._ui_log)

    # ═══════════════════════════════════════════════════
    # CHROME MANAGEMENT
    # ═══════════════════════════════════════════════════

    def _kill_chrome(self):
        """Kill existing Chrome processes for this profile"""
        self._log("[PRE] Killing Chrome...")
        killed = 0
        our = os.path.normpath(
            self.user_data_dir
        ).lower()

        for proc in psutil.process_iter(
            ['pid', 'name', 'cmdline']
        ):
            try:
                name = (
                    proc.info['name'] or ""
                ).lower()
                if 'chrome' not in name:
                    continue
                cmd = ' '.join(
                    proc.info.get('cmdline') or []
                ).lower()
                if our in cmd:
                    proc.kill()
                    killed += 1
            except Exception:
                pass

        # Clean lock files
        dirs = [self.user_data_dir]
        if self.profile_directory:
            dirs.append(os.path.join(
                self.user_data_dir,
                self.profile_directory
            ))

        for d in dirs:
            for lf in [
                "lockfile", "SingletonLock",
                "SingletonCookie", "SingletonSocket"
            ]:
                fp = os.path.join(d, lf)
                if os.path.exists(fp):
                    try:
                        os.remove(fp)
                    except Exception:
                        pass

        if killed:
            self._log(f"[PRE] Killed {killed}")
            time.sleep(3)
        else:
            self._log("[PRE] No matching Chrome")
            time.sleep(1)

    def _launch_chrome(self):
        """Launch Chrome with undetected-chromedriver"""
        self._log("[1/18] Launching Chrome...")

        options = uc.ChromeOptions()
        options.add_argument(
            f"--user-data-dir={self.user_data_dir}"
        )
        if self.profile_directory:
            options.add_argument(
                f"--profile-directory="
                f"{self.profile_directory}"
            )
        options.add_argument("--start-maximized")
        options.add_argument("--no-first-run")
        options.add_argument(
            "--no-default-browser-check"
        )
        options.add_argument("--disable-popup-blocking")
        options.add_argument("--disable-notifications")
        options.add_argument(
            "--disable-blink-features="
            "AutomationControlled"
        )

        self.driver = uc.Chrome(
            options=options,
            version_main=150
        )
        self.driver.implicitly_wait(10)

        # Remove webdriver flag
        self.driver.execute_script(
            "Object.defineProperty("
            "navigator, 'webdriver',"
            "{get: () => undefined});"
        )

        time.sleep(2)
        self.chrome_hwnd = self.window.find_chrome()

        if self.chrome_hwnd:
            self.mouse.set_chrome(self.chrome_hwnd)
            self.behavior.set_chrome(self.chrome_hwnd)

            rect = self.window.get_rect(
                self.chrome_hwnd
            )
            if rect:
                w = rect[2] - rect[0]
                h = rect[3] - rect[1]
                self._log(
                    f"[1/18] Chrome: {w}x{h}"
                )

            # Force maximize if too small
            if rect and (
                (rect[2] - rect[0]) < 800 or
                (rect[3] - rect[1]) < 600
            ):
                self.window.maximize(
                    self.chrome_hwnd
                )
                time.sleep(0.5)

            self.window.ensure_focused(
                self.chrome_hwnd
            )

        self._log("[1/18] ✅ Chrome launched!")
        return True

    def _take_screenshot(self, name="debug"):
        """Save screenshot for debugging"""
        try:
            path = os.path.join(
                os.path.dirname(__file__),
                f"debug_{name}_"
                f"{int(time.time())}.png"
            )
            self.driver.save_screenshot(path)
            self._log(f"[DBG] Screenshot: {path}")
        except Exception:
            pass

    # ═══════════════════════════════════════════════════
    # HELPER: FIND + CLICK (Extension → Win32)
    # ═══════════════════════════════════════════════════

    def _find_and_click(
        self, target_name,
        dynamic_data=None,
        timeout=10,
        required=True
    ):
        """
        Find element via extension, click via Win32
        Returns True on success, False on failure
        """
        self._log(f"[FIND] {target_name}...")

        result = self.bridge.find_element(
            target_name,
            dynamic_data=dynamic_data,
            timeout=timeout
        )

        if not result.get('found'):
            if required:
                self._log(
                    f"[FIND] ❌ {target_name} "
                    f"not found"
                )
            return False

        # Calculate screen coordinates from page coords
        page_x = result.get('x', 0)
        page_y = result.get('y', 0)
        screen_x_offset = result.get('screenX', 0)
        screen_y_offset = result.get('screenY', 0)
        outer_h = result.get('outerHeight', 0)
        inner_h = result.get('innerHeight', 0)
        ui_offset = outer_h - inner_h

        screen_x = int(screen_x_offset + page_x)
        screen_y = int(
            screen_y_offset + ui_offset + page_y
        )

        self._log(
            f"[FIND] ✅ '{result.get('text', '')[:30]}' "
            f"@ ({screen_x},{screen_y}) "
            f"score={result.get('score', 0)}"
        )

        # Pre-action fidgeting + click
        self.behavior.pre_action_fidget()
        self.mouse.click(screen_x, screen_y)
        return True

    def _find_position(
        self, target_name,
        dynamic_data=None,
        timeout=10
    ):
        """
        Find element - return screen coords only
        Does NOT click
        """
        result = self.bridge.find_element(
            target_name,
            dynamic_data=dynamic_data,
            timeout=timeout
        )

        if not result.get('found'):
            return None, None

        page_x = result.get('x', 0)
        page_y = result.get('y', 0)
        screen_x_offset = result.get('screenX', 0)
        screen_y_offset = result.get('screenY', 0)
        outer_h = result.get('outerHeight', 0)
        inner_h = result.get('innerHeight', 0)
        ui_offset = outer_h - inner_h

        screen_x = int(screen_x_offset + page_x)
        screen_y = int(
            screen_y_offset + ui_offset + page_y
        )

        return screen_x, screen_y

    # ═══════════════════════════════════════════════════
    # HELPER: SCREEN DETECTION
    # ═══════════════════════════════════════════════════

    def _get_screen(self):
        """Get current Facebook screen"""
        return self.bridge.get_screen(timeout=5)

    def _wait_for_screen(
        self, target_screens,
        timeout=30, log_prefix="WAIT"
    ):
        """Wait until on one of target screens"""
        if isinstance(target_screens, str):
            target_screens = [target_screens]

        self._log(
            f"[{log_prefix}] Waiting for: "
            f"{target_screens}"
        )

        start = time.time()
        last_log = 0

        while time.time() - start < timeout:
            elapsed = int(time.time() - start)
            screen = self._get_screen()

            if screen in target_screens:
                self._log(
                    f"[{log_prefix}] ✅ On '{screen}' "
                    f"({elapsed}s)"
                )
                return True

            if elapsed - last_log >= 5:
                self._log(
                    f"[{log_prefix}] {elapsed}s "
                    f"current: '{screen}'"
                )
                last_log = elapsed

            time.sleep(1)

        self._log(f"[{log_prefix}] ❌ Timeout!")
        return False

    def _check_login(self):
        """Check if logged in to Facebook"""
        screen = self.bridge.get_screen(timeout=5)
        return screen not in ['login', 'unknown']
            # ═══════════════════════════════════════════════════
    # NAVIGATION: OPEN FACEBOOK
    # ═══════════════════════════════════════════════════

    def _human_open_facebook(self):
        """
        Type facebook.com in address bar (human way)
        Only used if not already on Facebook
        """
        self._log("[NAV] Opening Facebook...")

        if self.chrome_hwnd:
            self.window.ensure_focused(
                self.chrome_hwnd
            )
        time.sleep(random.uniform(0.5, 1.0))

        # Focus address bar
        self.keyboard.address_bar()
        time.sleep(random.uniform(0.4, 0.8))

        # Type URL
        self.keyboard.type_text(
            "facebook.com",
            make_typos=False
        )
        time.sleep(random.uniform(0.3, 0.6))

        # Press enter
        self.keyboard.press_enter()
        self._log("[NAV] ⌨️ Typed facebook.com")

        # Wait for load
        self._log("[NAV] Waiting for Facebook...")
        time.sleep(random.uniform(4, 7))

        screen = self._get_screen()
        if screen in ['feed', 'profile', 'group']:
            self._log("[NAV] ✅ Facebook loaded")
            return True

        self._log(f"[NAV] ⚠️ Screen: {screen}")
        return True

    def _human_go_to_facebook_home(self):
        """Click Facebook logo to return to home feed"""
        self._log("[NAV] Going to Facebook home...")

        if self._find_and_click(
            'facebook_logo',
            timeout=8,
            required=False
        ):
            time.sleep(random.uniform(2, 4))
            if self._wait_for_screen(
                'feed', timeout=15, log_prefix="HOME"
            ):
                return True

        self._log("[NAV] ⚠️ Home nav failed")
        return False

    # ═══════════════════════════════════════════════════
    # NAVIGATION: PROFILE SWITCH TO PAGE
    # ═══════════════════════════════════════════════════

    def _human_switch_to_page(self, page_name):
        """
        Switch to target FB page via profile dropdown

        Flow:
        1. Check if already on target page
        2. Click profile pic (top-right)
        3. Wait for dropdown menu
        4. Find & click page name in menu
        5. If not visible, try "See all profiles"
        6. Wait for page switch to complete

        Returns:
            True on success, False on failure
        """
        if not page_name:
            self._log("[NAV] No page name, skipping")
            return True

        self._log(
            f"[NAV] Switching to page: '{page_name}'"
        )

        # Check current profile
        info = self.bridge.get_page_info()
        current = info.get('profile_name', '')

        if (current and
                page_name.lower().strip() in
                current.lower().strip()):
            self._log(
                "[NAV] ✅ Already on target page"
            )
            return True

        # Click profile switcher (top-right)
        self._log("[NAV] Opening profile menu...")
        self.behavior.think_pause(1.0, 2.0)

        if not self._find_and_click(
            'profile_switcher',
            timeout=8,
            required=False
        ):
            self._log(
                "[NAV] ⚠️ Profile menu not found"
            )
            return False

        # Wait for dropdown to open
        time.sleep(random.uniform(2, 3.5))

        # Try to find page directly in menu
        self._log(
            f"[NAV] Looking for '{page_name}' "
            f"in menu..."
        )
        if self._find_and_click(
            'page_in_menu',
            dynamic_data={'page_name': page_name},
            timeout=5,
            required=False
        ):
            self._log(
                "[NAV] ✅ Page found in dropdown"
            )
            time.sleep(random.uniform(3, 5))
            return True

        # Page not in visible list - try "See all profiles"
        self._log(
            "[NAV] Not in menu, trying "
            "'See all profiles'..."
        )
        if self._find_and_click(
            'see_all_profiles',
            timeout=5,
            required=False
        ):
            time.sleep(random.uniform(2, 3))

            # Now try to find page in full list
            if self._find_and_click(
                'page_in_menu',
                dynamic_data={'page_name': page_name},
                timeout=8
            ):
                self._log(
                    "[NAV] ✅ Page found in full list"
                )
                time.sleep(random.uniform(3, 5))
                return True

        self._log("[NAV] ❌ Page switch failed")
        return False

    # ═══════════════════════════════════════════════════
    # NAVIGATION: DISMISS SWITCHED POPUP
    # ═══════════════════════════════════════════════════

    def _dismiss_switched_popup(self):
        """
        Dismiss 'Switched to X' popup that appears
        after page switch

        Popup has:
        - Text: "You're now acting as..."
        - Buttons: [See Page] [Undo]
        - X close button (top-right of popup)

        We ignore all buttons and let it auto-dismiss
        OR click X if visible
        """
        self._log("[NAV] Checking for switched popup...")

        # Wait a bit for popup to appear
        time.sleep(random.uniform(1.5, 2.5))

        screen = self._get_screen()

        if screen != 'switched_popup':
            self._log(
                "[NAV] No switched popup (OK)"
            )
            return True

        self._log(
            "[NAV] ✅ Switched popup detected"
        )

        # Try to click X close button
        if self._find_and_click(
            'switched_popup_close',
            timeout=3,
            required=False
        ):
            self._log(
                "[NAV] ✅ Dismissed via X"
            )
            time.sleep(random.uniform(1, 2))
            return True

        # If no X found, popup will auto-dismiss
        # Just wait it out
        self._log(
            "[NAV] Waiting for auto-dismiss..."
        )
        for _ in range(10):
            time.sleep(1)
            if self._get_screen() != 'switched_popup':
                self._log(
                    "[NAV] ✅ Auto-dismissed"
                )
                return True

        self._log(
            "[NAV] ⚠️ Popup still visible, continuing"
        )
        return True

    # ═══════════════════════════════════════════════════
    # NAVIGATION: OPEN META BUSINESS SUITE
    # ═══════════════════════════════════════════════════

    def _human_open_business_suite(self):
        """
        Open Meta Business Suite from page profile

        Flow:
        1. Verify on page profile
        2. Scroll left sidebar to find "Meta Business Suite"
        3. Click the link (opens in NEW TAB)
        4. Wait for new tab
        5. Auto-switch to new tab
        6. Wait for Business Suite to load

        Returns:
            True on success, False on failure
        """
        self._log(
            "\n[NAV] Opening Meta Business Suite..."
        )

        # Verify we're on page profile
        screen = self._get_screen()
        if screen != 'page_profile':
            self._log(
                f"[NAV] ⚠️ Not on page_profile "
                f"(current: {screen})"
            )
            # Continue anyway - link might still be there

        # Get initial tab count (to detect new tab)
        tab_info_before = self.bridge.get_tab_info()
        initial_tabs = tab_info_before.get(
            'tabCount', 1
        )
        self._log(
            f"[NAV] Current tabs: {initial_tabs}"
        )

        # Ensure Chrome is focused
        if self.chrome_hwnd:
            self.window.ensure_focused(self.chrome_hwnd)
        time.sleep(random.uniform(0.5, 1.0))

        # STEP 1: Scroll sidebar to find BS link
        self._log(
            "[NAV] Scrolling sidebar for BS link..."
        )
        self.behavior.think_pause(0.8, 1.5)

        found = self.behavior.scroll_sidebar_to_find(
            self.bridge,
            'meta_business_suite',
            max_scrolls=8,
            scroll_amount=3
        )

        if not found:
            self._log(
                "[NAV] ❌ Business Suite link not found "
                "in sidebar"
            )
            # Fallback: type URL
            return self._fallback_type_bs_url()

        # STEP 2: Click the link
        self._log("[NAV] Clicking BS link...")
        self.behavior.think_pause(0.5, 1.2)

        if not self._find_and_click(
            'meta_business_suite',
            timeout=5,
            required=True
        ):
            self._log(
                "[NAV] ❌ Failed to click BS link"
            )
            return self._fallback_type_bs_url()

        self._log("[NAV] ✅ Clicked - waiting for new tab")

        # STEP 3: Wait for new tab to open
        time.sleep(random.uniform(2, 3))

        new_tab = self.bridge.wait_for_new_tab(
            timeout=15,
            check_interval=1
        )

        if not new_tab.get('success'):
            self._log(
                "[NAV] ⚠️ No new tab detected, "
                "checking current tab..."
            )
            # Maybe opened in same tab
            time.sleep(3)
        else:
            self._log(
                f"[NAV] ✅ New tab opened: "
                f"{new_tab.get('url', '')[:60]}"
            )
            # Focus Chrome after tab switch
            if self.chrome_hwnd:
                self.window.ensure_focused(
                    self.chrome_hwnd
                )
            time.sleep(random.uniform(2, 3))

        # STEP 4: Wait for Business Suite to load
        return self._wait_for_screen(
            [
                'business_home',
                'business_posts',
                'business_planner',
                'business_suite',
                'business_content'
            ],
            timeout=30,
            log_prefix="BS"
        )

    def _fallback_type_bs_url(self):
        """
        Fallback: Type business.facebook.com in address bar
        Used if BS link not found in sidebar
        """
        self._log(
            "[NAV] Fallback: Typing BS URL..."
        )

        if self.chrome_hwnd:
            self.window.ensure_focused(self.chrome_hwnd)
        time.sleep(random.uniform(0.5, 1.0))

        # Move mouse to address bar area first
        rect = self.window.get_rect(self.chrome_hwnd)
        if rect:
            addr_x = (rect[0] + rect[2]) // 2
            addr_y = rect[1] + 55
            self.mouse.move_to(addr_x, addr_y)
            time.sleep(random.uniform(0.2, 0.5))

        # Focus address bar
        self.keyboard.address_bar()
        time.sleep(random.uniform(0.4, 0.8))

        # Type URL
        self.keyboard.type_text(
            "business.facebook.com",
            make_typos=False
        )
        time.sleep(random.uniform(0.3, 0.6))

        # Press enter
        self.keyboard.press_enter()
        self._log("[NAV] ⌨️ Typed business.facebook.com")

        # Wait for load
        time.sleep(random.uniform(4, 6))

        return self._wait_for_screen(
            [
                'business_home',
                'business_posts',
                'business_planner',
                'business_suite',
                'business_content'
            ],
            timeout=30,
            log_prefix="BS_URL"
        )
            # ═══════════════════════════════════════════════════
    # COMPOSER: CLICK POST BUTTON (SMART)
    # ═══════════════════════════════════════════════════

    def _click_smart_post_button(self):
        """
        Click the Post button in Business Suite
        Text changes seasonally, so we use smart detection:
        1. Try smart_post_button (sibling of Create Reel)
        2. Fallback to create_post (text-based)
        """
        self._log("[POST] Finding smart post button...")

        # Try smart detection first (icon + sibling based)
        if self._find_and_click(
            'smart_post_button',
            timeout=8,
            required=False
        ):
            self._log("[POST] ✅ Smart button clicked")
            return True

        # Fallback to text-based
        self._log(
            "[POST] Smart failed, trying text-based..."
        )
        if self._find_and_click(
            'create_post',
            timeout=8,
            required=False
        ):
            self._log("[POST] ✅ Text button clicked")
            return True

        self._log("[POST] ❌ Post button not found")
        return False

    # ═══════════════════════════════════════════════════
    # COMPOSER: ATTACH VIDEO
    # ═══════════════════════════════════════════════════

    def _attach_video(self, file_path):
        """
        Attach video via OS file dialog

        Flow:
        1. Click "Add photo/video" button
        2. Wait for OS "Open" dialog
        3. Focus dialog
        4. Ctrl+L → paste file path → Enter
        5. Re-focus Chrome
        """
        self._log("[POST] Attaching video...")

        abs_path = os.path.abspath(file_path)
        if not os.path.exists(abs_path):
            self._log("[POST] ❌ File not found!")
            return False

        self._log(
            f"[POST] File: "
            f"{os.path.basename(abs_path)}"
        )

        # Click add media button
        if not self._find_and_click(
            'add_photo_video',
            timeout=10
        ):
            self._log(
                "[POST] ❌ Media button not found!"
            )
            self._take_screenshot("media_fail")
            return False

        # Wait for OS dialog
        self._log("[POST] Waiting for dialog...")
        time.sleep(random.uniform(1.5, 2.5))

        dialog = self.window.wait_for(
            "Open", timeout=8
        )

        # Copy path to clipboard
        pyperclip.copy(abs_path)

        if dialog:
            self._log("[POST] OS Dialog found!")
            self.window.focus(dialog)
            time.sleep(random.uniform(0.4, 0.8))

            # Ctrl+L to focus address bar in dialog
            self.keyboard.address_bar()
            time.sleep(random.uniform(0.3, 0.6))

            # Paste path
            self.keyboard.paste()
            time.sleep(random.uniform(0.4, 0.8))

            # Enter to open
            self.keyboard.press_enter()
            time.sleep(random.uniform(2.0, 3.5))
        else:
            self._log("[POST] Keyboard fallback...")
            time.sleep(0.5)
            self.keyboard.paste()
            time.sleep(0.5)
            self.keyboard.press_enter()
            time.sleep(random.uniform(2, 4))

        # Re-focus Chrome after dialog
        if self.chrome_hwnd:
            self.window.ensure_focused(
                self.chrome_hwnd
            )

        self._log("[POST] ✅ File attached!")
        return True

    # ═══════════════════════════════════════════════════
    # COMPOSER: WAIT FOR UPLOAD COMPLETE
    # ═══════════════════════════════════════════════════

    def _wait_for_upload_complete(
        self, max_wait=1800
    ):
        """
        Wait until video upload reaches 100%
        Uses bridge methods with progress callback
        """
        self._log(
            "[POST] Waiting for upload complete..."
        )

        def on_progress(percent):
            self._log(
                f"[POST] Upload progress: {percent}%"
            )

        result = self.bridge.wait_for_upload_complete(
            timeout=max_wait,
            check_interval=5,
            on_progress=on_progress
        )

        if result.get('success'):
            elapsed = result.get('elapsed', 0)
            self._log(
                f"[POST] ✅ Upload complete "
                f"({elapsed}s)"
            )
            # Extra buffer for UI update
            time.sleep(random.uniform(2, 4))
            return True

        self._log(
            f"[POST] ❌ Upload timeout after "
            f"{result.get('elapsed', 0)}s"
        )
        return False

    # ═══════════════════════════════════════════════════
    # COMPOSER: FILL DESCRIPTION/CAPTION
    # ═══════════════════════════════════════════════════

    def _fill_description(self, text):
        """
        Fill description/caption box
        Works for both reel description and post caption
        """
        self._log("[POST] Filling description...")

        if not text:
            self._log("[POST] No description, skipping")
            return True

        # Detect composer type
        screen = self._get_screen()
        is_reel = 'reel' in screen

        # Choose appropriate target
        target = 'reel_description' if is_reel \
            else 'caption_box'

        self._log(
            f"[POST] Using target: {target}"
        )

        # Find description box
        sx, sy = self._find_position(
            target, timeout=10
        )

        # Fallback to generic caption_box
        if not sx or not sy:
            self._log(
                "[POST] Trying generic caption_box..."
            )
            sx, sy = self._find_position(
                'caption_box', timeout=10
            )

        if not sx or not sy:
            self._log(
                "[POST] ⚠️ Description box not found"
            )
            return False

        # Click on box to focus
        self.mouse.click(sx, sy)
        time.sleep(random.uniform(0.5, 1.0))

        # Type description (truncate if too long)
        self.keyboard.type_text(
            text[:500],
            make_typos=True
        )

        self._log("[POST] ✅ Description typed")
        return True

    # ═══════════════════════════════════════════════════
    # COMPOSER: MULTI-STEP PUBLISH
    # ═══════════════════════════════════════════════════

    def _handle_multi_step_publish(self):
        """
        Smart publish - detects composer type and steps

        POST flow (1 step):
            → Click "Publish"

        REEL flow (3 steps):
            → Click "Next" (Create → Edit)
            → Click "Next" (Edit → Share)
            → Click "Share" (Share → Publishing)

        Returns:
            True on successful publish click, False otherwise
        """
        self._log("\n[POST] Starting publish flow...")

        max_transitions = 8
        publish_clicked = False

        for transition in range(max_transitions):
            time.sleep(random.uniform(2, 3))

            current_screen = self._get_screen()
            self._log(
                f"\n[POST] Step {transition+1}: "
                f"'{current_screen}'"
            )

            # ═══ FINAL STEP: SHARE (Reel) ═══
            if current_screen == 'composer_reel_share':
                self._log(
                    "[POST] On REEL SHARE step"
                )
                self.behavior.think_pause(1.5, 3.0)

                if self._find_and_click(
                    'reel_share_button',
                    timeout=8,
                    required=False
                ):
                    publish_clicked = True
                    self._log(
                        "[POST] ✅ REEL SHARE clicked"
                    )
                    break

                # Fallback to generic share
                if self._find_and_click(
                    'share_button',
                    timeout=5,
                    required=False
                ):
                    publish_clicked = True
                    self._log(
                        "[POST] ✅ Generic share clicked"
                    )
                    break

            # ═══ FINAL STEP: SHARE (Post) ═══
            elif current_screen == 'composer_share':
                self._log(
                    "[POST] On POST SHARE step"
                )
                self.behavior.think_pause(1.5, 3.0)

                if self._find_and_click(
                    'share_button',
                    timeout=8,
                    required=False
                ):
                    publish_clicked = True
                    self._log(
                        "[POST] ✅ SHARE clicked"
                    )
                    break

            # ═══ EDIT STEP (Reel) ═══
            elif current_screen == 'composer_reel_edit':
                self._log("[POST] On REEL EDIT step")
                self.behavior.think_pause(1.0, 2.0)

                if self._find_and_click(
                    'next_button',
                    timeout=8
                ):
                    self._log(
                        "[POST] ✅ Next clicked "
                        "(Edit → Share)"
                    )
                    time.sleep(random.uniform(3, 5))
                    continue

            # ═══ EDIT STEP (Post) ═══
            elif current_screen == 'composer_edit':
                self._log("[POST] On POST EDIT step")
                self.behavior.think_pause(1.0, 2.0)

                if self._find_and_click(
                    'next_button',
                    timeout=8
                ):
                    self._log(
                        "[POST] ✅ Next clicked"
                    )
                    time.sleep(random.uniform(3, 5))
                    continue

            # ═══ CREATE STEP ═══
            elif current_screen in [
                'composer_reel_create',
                'composer_create'
            ]:
                self._log(
                    f"[POST] On {current_screen} step"
                )
                self.behavior.think_pause(1.0, 2.0)

                # Reels use Next, Posts use Publish
                is_reel = 'reel' in current_screen

                if is_reel:
                    # REEL: Click Next to go to Edit
                    if self._find_and_click(
                        'next_button',
                        timeout=8
                    ):
                        self._log(
                            "[POST] ✅ Next clicked "
                            "(Create → Edit)"
                        )
                        time.sleep(
                            random.uniform(3, 5)
                        )
                        continue
                else:
                    # POST: Click Publish directly
                    if self._find_and_click(
                        'publish_button',
                        timeout=8,
                        required=False
                    ):
                        publish_clicked = True
                        self._log(
                            "[POST] ✅ PUBLISH clicked"
                        )
                        break

                    # Fallback to share
                    if self._find_and_click(
                        'share_button',
                        timeout=5,
                        required=False
                    ):
                        publish_clicked = True
                        self._log(
                            "[POST] ✅ Share clicked "
                            "(fallback)"
                        )
                        break

            # ═══ UNKNOWN / TRANSITIONING ═══
            else:
                self._log(
                    f"[POST] Unknown state: "
                    f"{current_screen}, retrying..."
                )

                # Try Next as fallback
                if self._find_and_click(
                    'next_button',
                    timeout=5,
                    required=False
                ):
                    self._log(
                        "[POST] Fallback Next clicked"
                    )
                    time.sleep(4)
                    continue

                # Try Publish
                if self._find_and_click(
                    'publish_button',
                    timeout=3,
                    required=False
                ):
                    publish_clicked = True
                    self._log(
                        "[POST] Fallback Publish"
                    )
                    break

                time.sleep(3)

        if not publish_clicked:
            self._log("[POST] ❌ Publish failed!")
            self._take_screenshot("publish_fail")
            return False

        return True

    # ═══════════════════════════════════════════════════
    # COMPOSER: WAIT FOR PUBLISHING OVERLAY
    # ═══════════════════════════════════════════════════

    def _wait_for_publishing_complete(self):
        """
        Wait for "Publishing your post" overlay to finish
        Then boost popup should appear
        """
        self._log("[POST] Waiting for publish...")

        max_wait = 180  # 3 minutes
        start = time.time()

        # First wait for publishing overlay to appear
        publishing_seen = False
        for _ in range(15):
            screen = self._get_screen()
            if screen == 'publishing':
                publishing_seen = True
                self._log(
                    "[POST] ⏳ Publishing overlay seen"
                )
                break
            time.sleep(1)

        # Wait for publishing overlay to disappear
        # OR boost popup to appear
        while time.time() - start < max_wait:
            elapsed = int(time.time() - start)
            screen = self._get_screen()

            if screen == 'boost_popup':
                self._log(
                    f"[POST] ✅ Published! "
                    f"Boost popup shown ({elapsed}s)"
                )
                return True

            if elapsed % 15 == 0 and elapsed > 0:
                self._log(
                    f"[POST] Waiting... {elapsed}s "
                    f"(screen: {screen})"
                )

            # If we've been out of publishing state
            # for a while, might be done
            if (publishing_seen and
                    screen != 'publishing' and
                    screen != 'unknown' and
                    elapsed > 30):
                self._log(
                    f"[POST] ✅ Published (no boost popup)"
                )
                return True

            time.sleep(2)

        self._log("[POST] ⚠️ Publish timeout")
        return False

    # ═══════════════════════════════════════════════════
    # COMPOSER: DISMISS BOOST POPUP
    # ═══════════════════════════════════════════════════

    def _dismiss_boost_popup(self):
        """
        Dismiss 'Boost your post' popup after publish
        Click "Maybe later" button
        """
        self._log("[POST] Checking boost popup...")

        screen = self._get_screen()
        if screen != 'boost_popup':
            self._log("[POST] No boost popup (OK)")
            return True

        self._log("[POST] ✅ Boost popup detected")
        self.behavior.think_pause(1.0, 2.5)

        # Try specific boost maybe_later first
        for attempt in range(5):
            if self._find_and_click(
                'boost_maybe_later',
                timeout=4,
                required=False
            ):
                time.sleep(2)
                new_screen = self._get_screen()
                if new_screen != 'boost_popup':
                    self._log(
                        "[POST] ✅ Boost dismissed"
                    )
                    return True

            # Fallback to generic maybe_later
            if self._find_and_click(
                'maybe_later',
                timeout=3,
                required=False
            ):
                time.sleep(2)
                new_screen = self._get_screen()
                if new_screen != 'boost_popup':
                    self._log(
                        "[POST] ✅ Boost dismissed "
                        "(generic)"
                    )
                    return True

            time.sleep(1)

        # Last resort: press Escape
        self._log("[POST] Trying Escape key...")
        try:
            self.keyboard.press_escape()
            time.sleep(2)
        except Exception:
            pass

        return True

    # ═══════════════════════════════════════════════════
    # MAIN UPLOAD FLOW (V8.0)
    # ═══════════════════════════════════════════════════

    def upload_video(
        self,
        video_path,
        title,
        page_name="",
        warmup_config=None,
        schedule_time="NOW",
        thumb_path=None,
        ui_log=print,
    ):
        """
        Complete upload flow V8.0

        Args:
            video_path: Path to video file
            title: Caption/description text
            page_name: Target FB page name
            warmup_config: {'enabled': bool, 'min': int, 'max': int}
            schedule_time: Ignored (schedule in tool, not FB)
            thumb_path: Optional thumbnail
            ui_log: Logging function

        Returns:
            True on success, False on failure
        """
        self._ui_log = ui_log
        self._upload_start = time.time()

        self._log("=" * 55)
        self._log("🤖 HYBRID UPLOADER V8.0")
        self._log("   HUMAN NAVIGATION + MOUSE + SIDEBAR")
        self._log(f"📁 Page  : {page_name}")
        self._log(
            f"🎬 Video : "
            f"{os.path.basename(video_path)}"
        )
        self._log(f"📅 Sched : {schedule_time}")
        self._log("=" * 55)

        if not os.path.exists(video_path):
            self._log(
                f"[-] Not found: {video_path}"
            )
            return False

        try:
            # ═══ STEP 1/18: Kill + Launch Chrome ═══
            self._log("\n[STEP 1/18] Chrome setup")
            self._kill_chrome()
            if not self._launch_chrome():
                return False

            # ═══ STEP 2/18: Wait for extension ═══
            self._log("\n[STEP 2/18] Extension check")
            time.sleep(5)
            if not self.bridge.wait_for_extension(
                timeout=25
            ):
                self._log(
                    "[-] ❌ Extension not connected!"
                )
                return False
            self._log("[STEP 2/18] ✅ Extension ready")

            # ═══ STEP 3/18: Open Facebook ═══
            self._log("\n[STEP 3/18] Open Facebook")
            time.sleep(3)
            current_screen = self._get_screen()
            self._log(
                f"[STEP 3/18] Current: {current_screen}"
            )

            fb_screens = [
                'feed', 'profile', 'group', 'watch',
                'marketplace', 'notifications',
                'messages', 'reel', 'page_profile'
            ]

            if current_screen not in fb_screens:
                self._log(
                    "[STEP 3/18] Not on FB, opening..."
                )
                self._human_open_facebook()
                time.sleep(random.uniform(3, 5))
                current_screen = self._get_screen()

            if current_screen == 'login':
                self._log("[-] ❌ Not logged in!")
                self._take_screenshot("login_fail")
                return False

            # Go to home feed if on other page
            if current_screen not in [
                'feed', 'page_profile'
            ]:
                self._log(
                    f"[STEP 3/18] On {current_screen}, "
                    f"going home..."
                )
                self._human_go_to_facebook_home()
                time.sleep(random.uniform(2, 4))

            # ═══ STEP 4/18: Human Warmup ═══
            self._log("\n[STEP 4/18] Human warmup")
            if (warmup_config and
                    warmup_config.get("enabled")):
                w_min = warmup_config.get('min', 15)
                w_max = warmup_config.get('max', 45)
                dur = random.randint(w_min, w_max)
                self.behavior.warmup_scroll(
                    self.driver, dur
                )
            else:
                self._log("[STEP 4/18] Skipped")
                time.sleep(random.uniform(2, 4))

            # ═══ STEP 5/18: Switch to Target Page ═══
            self._log("\n[STEP 5/18] Switch to page")
            if page_name:
                self.behavior.think_pause(1.5, 3.0)

                if not self._human_switch_to_page(
                    page_name
                ):
                    self._log(
                        "[STEP 5/18] ⚠️ Page switch "
                        "failed, continuing..."
                    )

                # ═══ STEP 6/18: Dismiss popup ═══
                self._log(
                    "\n[STEP 6/18] Dismiss popup"
                )
                self._dismiss_switched_popup()
            else:
                self._log(
                    "[STEP 5/18] No page name, skipped"
                )

            # ═══ STEP 7/18: Verify page profile ═══
            self._log("\n[STEP 7/18] Verify page")
            time.sleep(random.uniform(2, 3))
            screen = self._get_screen()
            self._log(
                f"[STEP 7/18] Current screen: {screen}"
            )

            # ═══ STEP 8-10/18: Open Business Suite ═══
            self._log(
                "\n[STEP 8-10/18] Open Business Suite"
            )
            self.behavior.think_pause(1.5, 3.0)

            if not self._human_open_business_suite():
                self._log(
                    "[STEP 8-10/18] ❌ BS open failed"
                )
                self._take_screenshot("bs_fail")
                return False

            self._log(
                "[STEP 8-10/18] ✅ Business Suite loaded"
            )
            time.sleep(random.uniform(3, 5))

            # ═══ STEP 11/18: Click Post Button ═══
            self._log("\n[STEP 11/18] Click Post button")
            self.behavior.think_pause(2.0, 4.0)

            if not self._click_smart_post_button():
                self._log(
                    "[STEP 11/18] ❌ Post button failed"
                )
                self._take_screenshot("post_btn_fail")
                return False

            # Wait for composer to load
            time.sleep(random.uniform(3, 5))
            if not self._wait_for_screen(
                [
                    'composer_create',
                    'composer_reel_create'
                ],
                timeout=15,
                log_prefix="COMPOSER"
            ):
                self._log(
                    "[STEP 11/18] ⚠️ Composer timeout, "
                    "continuing..."
                )

            # ═══ STEP 12/18: Attach Video ═══
            self._log("\n[STEP 12/18] Attach video")
            self.behavior.think_pause(1.5, 3.0)

            if not self._attach_video(video_path):
                return False

            # ═══ STEP 13/18: Wait Upload Complete ═══
            self._log(
                "\n[STEP 13/18] Wait upload complete"
            )
            time.sleep(random.uniform(3, 5))

            if not self._wait_for_upload_complete(1800):
                self._log(
                    "[STEP 13/18] ❌ Upload timeout"
                )
                return False

            # ═══ STEP 14/18: Fill Description ═══
            self._log("\n[STEP 14/18] Fill description")
            if title:
                self.behavior.think_pause(1.0, 2.5)
                self._fill_description(title)
                time.sleep(random.uniform(1, 2.5))
            else:
                self._log("[STEP 14/18] No description")

            # ═══ STEP 15-16/18: Multi-step Publish ═══
            self._log(
                "\n[STEP 15-16/18] Publish flow"
            )
            self.behavior.think_pause(2.0, 4.0)

            if not self._handle_multi_step_publish():
                return False

            # ═══ STEP 17/18: Wait Publishing ═══
            self._log(
                "\n[STEP 17/18] Wait publishing"
            )
            time.sleep(random.uniform(2, 4))
            self._wait_for_publishing_complete()

            # ═══ STEP 18/18: Dismiss Boost ═══
            self._log("\n[STEP 18/18] Dismiss boost")
            time.sleep(random.uniform(2, 4))
            self._dismiss_boost_popup()

            # ═══ SUCCESS ═══
            elapsed = round(
                time.time() - self._upload_start, 1
            )
            self._log("\n" + "=" * 55)
            self._log(
                f"✅✅ PUBLISHED! ({elapsed}s)"
            )
            self._log("=" * 55)

            time.sleep(random.uniform(2, 4))
            return True

        except Exception as e:
            self._log(
                f"[-] FATAL: {type(e).__name__}: "
                f"{str(e)[:200]}"
            )
            traceback.print_exc()
            self._take_screenshot("fatal_error")
            return False

        finally:
            if self.driver:
                try:
                    time.sleep(3)
                    self.driver.quit()
                    self._log("[*] Browser closed.")
                except Exception:
                    pass


# ═══════════════════════════════════════════════════════
# STANDALONE TEST
# ═══════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 55)
    print("HYBRID UPLOADER V8.0 - COMPLETE HUMAN FLOW")
    print("=" * 55)
    print("\n⚠️  REQUIREMENTS:")
    print("   1. Chrome extension installed & connected")
    print("   2. Logged into Facebook")
    print("   3. Target page accessible in profile menu")
    print()

    # Initialize bridge once
    HybridFacebookUploader.init_bridge()
    print()

    # Get inputs
    chrome_path = input(
        "Chrome profile path: "
    ).strip()
    video_path = input(
        "Video file path: "
    ).strip()
    caption = (
        input("Caption/Description: ").strip() or
        "Test upload 🔥"
    )
    page_name = (
        input("Target page name: ").strip() or ""
    )

    # Create uploader
    uploader = HybridFacebookUploader(
        chrome_user_data_dir=chrome_path
    )

    # Run upload
    result = uploader.upload_video(
        video_path=video_path,
        title=caption,
        page_name=page_name,
        warmup_config={
            "enabled": True,
            "min": 15,
            "max": 30
        },
        schedule_time="NOW",
    )

    print()
    print("✅ SUCCESS!" if result else "❌ FAILED!")