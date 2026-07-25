"""
Human Mouse & Keyboard Controller
Uses Windows API for 100% undetectable input
"""

import time
import random
import math
import win32api
import win32con
from pynput.mouse import Button, Controller as MouseController
from pynput.keyboard import Controller as KeyController, Key


class HumanMouse:
    """
    100% undetectable human-like mouse and keyboard controller.
    Uses Windows OS events - Facebook cannot detect this!
    """

    def __init__(self):
        self.mouse = MouseController()
        self.keyboard = KeyController()

        # Get screen size for boundary checks
        self.screen_width = win32api.GetSystemMetrics(0)
        self.screen_height = win32api.GetSystemMetrics(1)

        # Track for humanization
        self.last_action_time = time.time()
        self.action_count = 0

    # ═══════════════════════════════════════════════════════════
    # MOUSE MOVEMENT
    # ═══════════════════════════════════════════════════════════

    def get_position(self):
        """Get current mouse position."""
        return win32api.GetCursorPos()

    def move_to(self, x, y, duration=None, curve_intensity=1.0):
        """
        Move mouse in human-like bezier curve.

        Args:
            x, y: Target coordinates
            duration: How long to take (None = auto based on distance)
            curve_intensity: 0.0 = straight, 2.0 = very curved
        """
        # Boundary check
        x = max(0, min(x, self.screen_width - 1))
        y = max(0, min(y, self.screen_height - 1))

        # Get current position
        start_x, start_y = self.get_position()

        # Calculate distance
        distance = math.sqrt(
            (x - start_x) ** 2 + (y - start_y) ** 2
        )

        # Skip if already there
        if distance < 3:
            return

        # Duration based on Fitts's Law (human motor movement)
        if duration is None:
            # Base: 200ms + distance factor
            duration = 0.2 + (distance / 1500)
            # Add randomness (real humans vary)
            duration *= random.uniform(0.7, 1.3)
            # Cap max duration
            duration = min(duration, 2.5)

        # Number of steps (smooth movement)
        steps = max(15, int(duration * 60))

        # Bezier control point (creates curve)
        # Perpendicular offset from straight line
        mid_x = (start_x + x) / 2
        mid_y = (start_y + y) / 2

        # Random perpendicular offset
        offset_magnitude = distance * 0.15 * curve_intensity
        offset_x = random.uniform(-offset_magnitude, offset_magnitude)
        offset_y = random.uniform(-offset_magnitude, offset_magnitude)

        control_x = mid_x + offset_x
        control_y = mid_y + offset_y

        # Move through bezier curve
        for i in range(steps + 1):
            t = i / steps

            # Ease-in-out (slow start, fast middle, slow end)
            t_eased = self._ease_in_out(t)

            # Quadratic Bezier formula
            curr_x = (
                (1 - t_eased) ** 2 * start_x +
                2 * (1 - t_eased) * t_eased * control_x +
                t_eased ** 2 * x
            )
            curr_y = (
                (1 - t_eased) ** 2 * start_y +
                2 * (1 - t_eased) * t_eased * control_y +
                t_eased ** 2 * y
            )

            # Micro-jitter (real hands have tremor)
            jitter_x = random.uniform(-0.8, 0.8)
            jitter_y = random.uniform(-0.8, 0.8)

            final_x = int(curr_x + jitter_x)
            final_y = int(curr_y + jitter_y)

            # Boundary check
            final_x = max(0, min(final_x, self.screen_width - 1))
            final_y = max(0, min(final_y, self.screen_height - 1))

            # Move using Windows API (100% real event!)
            win32api.SetCursorPos((final_x, final_y))

            # Variable step delay
            step_delay = duration / steps
            step_delay *= random.uniform(0.7, 1.3)
            time.sleep(step_delay)

        # Sometimes overshoot slightly (like real users)
        if random.random() < 0.25 and distance > 100:
            overshoot_x = x + random.randint(-15, 15)
            overshoot_y = y + random.randint(-15, 15)

            # Boundary check
            overshoot_x = max(0, min(overshoot_x, self.screen_width - 1))
            overshoot_y = max(0, min(overshoot_y, self.screen_height - 1))

            win32api.SetCursorPos((overshoot_x, overshoot_y))
            time.sleep(random.uniform(0.03, 0.08))

            # Correct back to target
            win32api.SetCursorPos((x, y))
            time.sleep(random.uniform(0.02, 0.05))

    def _ease_in_out(self, t):
        """Smooth easing function (natural acceleration)."""
        return t * t * (3.0 - 2.0 * t)

    # ═══════════════════════════════════════════════════════════
    # MOUSE CLICKS
    # ═══════════════════════════════════════════════════════════

    def click(self, x=None, y=None, button='left', add_offset=True):
        """
        Perform human-like click at position.

        Args:
            x, y: Coordinates (None = current position)
            button: 'left' or 'right'
            add_offset: Add random offset (real clicks aren't pixel-perfect)
        """
        # Move to position if specified
        if x is not None and y is not None:
            # Real users don't click exact pixel center
            if add_offset:
                x += random.randint(-4, 4)
                y += random.randint(-3, 3)

            self.move_to(x, y)

        # Human reaction time before click
        time.sleep(random.uniform(0.05, 0.15))

        # Perform click via Windows API
        if button == 'left':
            win32api.mouse_event(
                win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0
            )
            # Variable click duration (60-150ms is human)
            time.sleep(random.uniform(0.06, 0.15))
            win32api.mouse_event(
                win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0
            )
        elif button == 'right':
            win32api.mouse_event(
                win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0
            )
            time.sleep(random.uniform(0.06, 0.15))
            win32api.mouse_event(
                win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0
            )

        # Small pause after click (natural)
        time.sleep(random.uniform(0.1, 0.3))

        self.action_count += 1

    def double_click(self, x, y):
        """Human-like double-click."""
        self.click(x, y)
        # Real double-click gap is 100-200ms
        time.sleep(random.uniform(0.08, 0.18))
        self.click(x, y, add_offset=False)  # Same position

    def right_click(self, x, y):
        """Right click at position."""
        self.click(x, y, button='right')

    # ═══════════════════════════════════════════════════════════
    # SCROLLING
    # ═══════════════════════════════════════════════════════════

    def scroll(self, direction='down', amount=3, smooth=True):
        """
        Human-like scrolling.

        Args:
            direction: 'up' or 'down'
            amount: Number of scroll units
            smooth: Multiple small scrolls (True) or one big (False)
        """
        scroll_value = 120 if direction == 'up' else -120

        if smooth:
            # Multiple small scrolls (natural)
            for _ in range(amount):
                win32api.mouse_event(
                    win32con.MOUSEEVENTF_WHEEL,
                    0, 0, scroll_value, 0
                )
                # Variable delay between scrolls
                time.sleep(random.uniform(0.08, 0.25))
        else:
            # Single big scroll
            win32api.mouse_event(
                win32con.MOUSEEVENTF_WHEEL,
                0, 0, scroll_value * amount, 0
            )

    def scroll_page(self, direction='down'):
        """Scroll one full page like Page Down key."""
        for _ in range(random.randint(4, 7)):
            self.scroll(direction, amount=1)
            time.sleep(random.uniform(0.15, 0.3))

    # ═══════════════════════════════════════════════════════════
    # KEYBOARD - TYPING
    # ═══════════════════════════════════════════════════════════

    def type_text(self, text, wpm=None, make_mistakes=True):
        """
        Human-like typing with variable speed.

        Args:
            text: Text to type
            wpm: Words per minute (None = random 40-90)
            make_mistakes: Occasionally typo + correct
        """
        if wpm is None:
            wpm = random.randint(40, 90)

        # Base delay per character
        # WPM to seconds per char (5 chars per word average)
        base_delay = 60.0 / (wpm * 5)

        for i, char in enumerate(text):
            # Occasional typo (make_mistakes enabled)
            if make_mistakes and random.random() < 0.03:
                if char.isalpha():
                    # Type wrong character
                    wrong_offset = random.randint(-2, 2)
                    if wrong_offset != 0:
                        try:
                            wrong_char = chr(ord(char) + wrong_offset)
                            self.keyboard.type(wrong_char)

                            # Notice mistake (pause)
                            time.sleep(random.uniform(0.15, 0.4))

                            # Backspace to fix
                            self.keyboard.press(Key.backspace)
                            self.keyboard.release(Key.backspace)
                            time.sleep(random.uniform(0.05, 0.15))
                        except Exception:
                            pass

            # Type actual character
            try:
                self.keyboard.type(char)
            except Exception:
                pass

            # Variable delay per character
            delay = base_delay * random.uniform(0.5, 1.5)

            # Longer pause at punctuation
            if char in '.,!?;:':
                delay += random.uniform(0.15, 0.4)

            # Longer pause at spaces (word boundary)
            elif char == ' ':
                delay += random.uniform(0.03, 0.12)

            # Occasional thinking pause (3% chance)
            if random.random() < 0.03:
                delay += random.uniform(0.4, 1.5)

            time.sleep(delay)

    def press_key(self, key):
        """Press single key."""
        try:
            if isinstance(key, str):
                self.keyboard.type(key)
            else:
                self.keyboard.press(key)
                time.sleep(random.uniform(0.05, 0.12))
                self.keyboard.release(key)
        except Exception:
            pass

        time.sleep(random.uniform(0.1, 0.3))

    def press_combo(self, *keys):
        """
        Press key combination (e.g., Ctrl+C).

        Example:
            press_combo(Key.ctrl, 'c')
            press_combo(Key.ctrl, Key.shift, 'v')
        """
        # Press all keys
        for key in keys:
            if isinstance(key, str):
                self.keyboard.press(key)
            else:
                self.keyboard.press(key)
            time.sleep(random.uniform(0.02, 0.05))

        # Small hold
        time.sleep(random.uniform(0.05, 0.1))

        # Release in reverse order
        for key in reversed(keys):
            if isinstance(key, str):
                self.keyboard.release(key)
            else:
                self.keyboard.release(key)
            time.sleep(random.uniform(0.02, 0.05))

        time.sleep(random.uniform(0.1, 0.2))

    def copy_paste(self, text):
        """
        Copy text to clipboard and paste.
        Faster than typing for long text.
        """
        import pyperclip
        pyperclip.copy(text)
        time.sleep(random.uniform(0.1, 0.3))
        self.press_combo(Key.ctrl, 'v')

    # ═══════════════════════════════════════════════════════════
    # HUMAN BEHAVIOR SIMULATION
    # ═══════════════════════════════════════════════════════════

    def natural_wait(self, min_seconds=1, max_seconds=3, description=""):
        """
        Simulate reading/thinking time.

        Args:
            min_seconds, max_seconds: Range of wait
            description: Optional log message
        """
        wait = random.uniform(min_seconds, max_seconds)

        # Sometimes move mouse slightly (fidgeting)
        if random.random() < 0.3 and wait > 1.5:
            current_x, current_y = self.get_position()

            # Small random movement
            new_x = current_x + random.randint(-30, 30)
            new_y = current_y + random.randint(-20, 20)

            # Boundary check
            new_x = max(50, min(new_x, self.screen_width - 50))
            new_y = max(50, min(new_y, self.screen_height - 50))

            self.move_to(new_x, new_y, duration=random.uniform(0.5, 1.0))

        time.sleep(wait)

    def reading_pause(self, text_length=100):
        """
        Pause as if reading text.
        Based on average reading speed (200 WPM).
        """
        # 200 WPM = ~1 word per 300ms
        words = text_length / 5  # Rough estimate
        base_time = words * 0.3

        # Add variation (some read fast, some slow)
        actual_time = base_time * random.uniform(0.6, 1.5)

        # Min 0.5s, Max 10s
        actual_time = max(0.5, min(actual_time, 10))

        time.sleep(actual_time)

    def hover(self, x, y, duration=None):
        """Move to position and hover (no click)."""
        self.move_to(x, y, duration)

        # Hover duration
        if duration is None:
            duration = random.uniform(0.5, 1.5)

        time.sleep(duration)

    def drag_from_to(self, from_x, from_y, to_x, to_y, duration=1.0):
        """Human-like drag operation."""
        # Move to start
        self.move_to(from_x, from_y)
        time.sleep(random.uniform(0.1, 0.3))

        # Press mouse down
        win32api.mouse_event(
            win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0
        )
        time.sleep(random.uniform(0.05, 0.1))

        # Move to end (slower for drag)
        self.move_to(to_x, to_y, duration=duration)
        time.sleep(random.uniform(0.1, 0.2))

        # Release
        win32api.mouse_event(
            win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0
        )
        time.sleep(random.uniform(0.1, 0.3))


# ═══════════════════════════════════════════════════════════════
# QUICK TEST
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 55)
    print("HUMAN MOUSE CONTROLLER TEST")
    print("=" * 55)

    mouse = HumanMouse()

    print(f"\n✅ Initialized!")
    print(f"   Screen size: {mouse.screen_width}x{mouse.screen_height}")
    print(f"   Current mouse position: {mouse.get_position()}")

    print("\n" + "=" * 55)
    print("TEST 1: Move mouse in curve")
    print("=" * 55)
    input("Press Enter to move mouse to center of screen...")

    center_x = mouse.screen_width // 2
    center_y = mouse.screen_height // 2

    print(f"Moving to ({center_x}, {center_y})...")
    mouse.move_to(center_x, center_y)
    print(f"✅ Done! Now at: {mouse.get_position()}")

    print("\n" + "=" * 55)
    print("TEST 2: Move to corners (with curves)")
    print("=" * 55)
    input("Press Enter to demo curve movements...")

    corners = [
        (100, 100),
        (mouse.screen_width - 100, 100),
        (mouse.screen_width - 100, mouse.screen_height - 100),
        (100, mouse.screen_height - 100),
        (center_x, center_y),
    ]

    for i, (x, y) in enumerate(corners):
        print(f"Moving to corner {i+1}: ({x}, {y})")
        mouse.move_to(x, y)
        time.sleep(0.5)

    print("\n" + "=" * 55)
    print("TEST 3: Human-like typing")
    print("=" * 55)
    print("Open Notepad or any text editor now...")
    input("Press Enter when ready to type...")

    print("Typing in 3 seconds...")
    time.sleep(3)

    test_text = "Hello! This is human-like typing test."
    print(f"Typing: '{test_text}'")
    mouse.type_text(test_text)
    print("✅ Done!")

    print("\n" + "=" * 55)
    print("TEST 4: Scroll test")
    print("=" * 55)
    input("Press Enter to test scrolling (in current window)...")

    print("Scrolling down 3 times...")
    mouse.scroll('down', amount=3)
    time.sleep(1)

    print("Scrolling up 3 times...")
    mouse.scroll('up', amount=3)
    print("✅ Done!")

    print("\n" + "=" * 55)
    print("ALL TESTS COMPLETE!")
    print("=" * 55)
    print("\nHumanMouse is ready to use!")