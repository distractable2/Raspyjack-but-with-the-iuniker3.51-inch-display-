#!/usr/bin/env python3
"""Guided touch calibration and color check for the DPI panel.

RaspyJack runs this once, before its menu first opens. Run it again from
Payloads > Utilities > screen_setup, or over SSH:

    sudo systemctl stop raspyjack
    sudo python3 /root/Raspyjack/display_setup.py
    sudo systemctl start raspyjack

    --first-run   do nothing if touch is already calibrated
    --reset       forget the saved settings, so the next start asks again
"""
import argparse
import itertools
import select
import statistics
import sys
import time

from PIL import Image, ImageDraw, ImageFont

import panel_config

W, H = 480, 320
# Tapped in this order: top left, top right, bottom right, bottom left.
TARGETS = ((40, 40), (440, 40), (440, 280), (40, 280))
CHECKS = ((150, 95), (345, 215))    # off-centre, so a flipped axis can't pass
CHECK_LIMIT = 40                    # pixels
MIN_SPAN = 300                      # raw units between opposite targets
IDLE = 60                           # seconds without a tap before giving up
ATTEMPTS = 3

BLACK, WHITE = (0, 0, 0), (255, 255, 255)
NAMED = {"RED": (255, 0, 0), "GREEN": (0, 255, 0), "BLUE": (0, 0, 255),
         "CYAN": (0, 255, 255), "MAGENTA": (255, 0, 255), "YELLOW": (255, 255, 0)}


class NoAnswer(Exception):
    """Nobody touched the screen in time."""


# ── Calibration maths ─────────────────────────────────────────────────────

def solve_touch(taps):
    """Turn raw readings for TARGETS into a calibration, or None if unclear."""
    tl, tr, br, bl = taps
    # Which raw axis changes when moving left to right?
    across = [abs(tr[i] - tl[i]) + abs(br[i] - bl[i]) for i in (0, 1)]
    down = [abs(bl[i] - tl[i]) + abs(br[i] - tr[i]) for i in (0, 1)]
    x_axis = 0 if across[0] > across[1] else 1
    y_axis = 1 - x_axis
    if across[x_axis] < 2 * across[y_axis] or down[y_axis] < 2 * down[x_axis]:
        return None

    def edges(near, far, axis, first, last, size):
        near_value = (near[0][axis] + near[1][axis]) / 2
        far_value = (far[0][axis] + far[1][axis]) / 2
        span = far_value - near_value
        uneven = max(abs(near[0][axis] - near[1][axis]),
                     abs(far[0][axis] - far[1][axis]))
        if abs(span) < MIN_SPAN or uneven > abs(span) * 0.15:
            return None
        step = span / (last - first)
        return [round(near_value - step * first),
                round(near_value + step * (size - 1 - first))]

    x = edges((tl, bl), (tr, br), x_axis, 40, 440, W)
    y = edges((tl, tr), (bl, br), y_axis, 40, 280, H)
    return {"swap_xy": x_axis == 1, "x": x, "y": y} if x and y else None


def to_pixel(calibration, raw):
    x, y = (raw[1], raw[0]) if calibration["swap_xy"] else raw
    result = []
    for value, (first, last), size in ((x, calibration["x"], W),
                                       (y, calibration["y"], H)):
        fraction = (value - first) / (last - first)
        result.append(round(max(0.0, min(1.0, fraction)) * (size - 1)))
    return tuple(result)


def solve_color(seen):
    """Find the correction for a panel that showed red, green, blue as *seen*.

    A panel can swap its color channels, invert them, or both. Each of the 12
    combinations gives a different set of answers. None means no combination
    fits, which points at wiring or pins rather than at channel order.
    """
    want = [NAMED[name] for name in seen]
    for order in itertools.permutations(range(3)):
        for invert in (False, True):
            shown = []
            for name in ("RED", "GREEN", "BLUE"):
                pixel = [NAMED[name][source] for source in order]
                shown.append(tuple(255 - v if invert else v for v in pixel))
            if shown == want:
                undo = [order.index(channel) for channel in range(3)]
                return {"order": undo, "invert": invert}
    return None


# ── Touch input ───────────────────────────────────────────────────────────

class Touch:
    """Raw taps straight from the kernel touch device."""

    def __init__(self):
        import evdev
        self.codes = evdev.ecodes
        self.device = None
        for path in sorted(evdev.list_devices()):
            device = evdev.InputDevice(path)
            if any(word in device.name.lower()
                   for word in ("ads7846", "xpt2046", "touch")):
                self.device = device
                break
            device.close()
        if self.device is None:
            raise LookupError("no touch device found")
        try:
            self.device.grab()
        except OSError:
            pass

    def close(self):
        try:
            self.device.ungrab()
        except OSError:
            pass
        self.device.close()

    def tap(self, timeout):
        """Wait for one press and release; return its (x, y) or None."""
        codes, device = self.codes, self.device
        while select.select([device.fd], [], [], 0)[0]:     # drop old events
            list(device.read())
        x = device.absinfo(codes.ABS_X).value
        y = device.absinfo(codes.ABS_Y).value
        down, samples = False, []
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if not select.select([device.fd], [], [], 0.2)[0]:
                continue
            for event in device.read():
                if event.type == codes.EV_ABS and event.code == codes.ABS_X:
                    x = event.value
                elif event.type == codes.EV_ABS and event.code == codes.ABS_Y:
                    y = event.value
                elif event.type == codes.EV_KEY and event.code == codes.BTN_TOUCH:
                    if event.value:
                        down, samples = True, []
                    elif samples:
                        return (statistics.median(s[0] for s in samples),
                                statistics.median(s[1] for s in samples))
                    else:
                        down = False
                elif event.type == codes.EV_SYN and down:
                    samples.append((x, y))
        return None


# ── Screens ───────────────────────────────────────────────────────────────

def _font(size):
    return ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)


class Setup:
    def __init__(self, screen, touch):
        self.screen = screen
        self.touch = touch
        self.calibration = None
        self.big, self.normal, self.small = _font(24), _font(18), _font(15)

    def _page(self):
        image = Image.new("RGB", (W, H), BLACK)
        return image, ImageDraw.Draw(image)

    def _text(self, draw, y, text, font=None, x=W // 2, fill=WHITE):
        draw.text((x, y), text, font=font or self.normal, fill=fill, anchor="mm")

    def _show(self, image):
        self.screen.LCD_ShowImage(image, 0, 0)

    def _tap(self):
        raw = self.touch.tap(IDLE)
        if raw is None:
            raise NoAnswer
        return raw

    def message(self, *lines, seconds=2.5):
        image, draw = self._page()
        for number, line in enumerate(lines):
            self._text(draw, 125 + number * 32, line, None if number else self.big)
        self._show(image)
        time.sleep(seconds)

    def _target(self, point, title, note):
        image, draw = self._page()
        self._text(draw, 145, title, self.big)
        self._text(draw, 178, note, self.small)
        x, y = point
        draw.line((x - 18, y, x + 18, y), fill=WHITE, width=3)
        draw.line((x, y - 18, x, y + 18), fill=WHITE, width=3)
        draw.ellipse((x - 10, y - 10, x + 10, y + 10), outline=WHITE, width=2)
        self._show(image)
        return self._tap()

    def choose(self, draw_page, options, top):
        """Show buttons in rows of three; return the label that was tapped."""
        image, draw = self._page()
        draw_page(draw)
        columns = min(3, len(options))
        width, boxes = W // columns, []
        height = 58
        for number, label in enumerate(options):
            x = (number % columns) * width
            y = top + (number // columns) * height
            box = (x + 6, y + 4, x + width - 6, y + height - 4)
            draw.rectangle(box, outline=WHITE, width=2)
            self._text(draw, y + height // 2, label, x=x + width // 2)
            boxes.append((label, box))
        self._show(image)
        while True:
            x, y = to_pixel(self.calibration, self._tap())
            for label, (x0, y0, x1, y1) in boxes:
                if x0 <= x <= x1 and y0 <= y <= y1:
                    return label

    # ── Steps ──

    def calibrate_touch(self):
        for _attempt in range(ATTEMPTS):
            taps = [self._target(point, "Tap the cross",
                                 f"Touch setup {number} of 4. Use a stylus or fingertip.")
                    for number, point in enumerate(TARGETS, 1)]
            found = solve_touch(taps)
            if found and all(self._close_enough(found, point, number)
                             for number, point in enumerate(CHECKS, 1)):
                self.calibration = found
                return True
            self.message("That didn't line up", "Let's try again.")
        return False

    def _close_enough(self, calibration, point, number):
        raw = self._target(point, "Checking", f"Tap the cross. {number} of 2")
        x, y = to_pixel(calibration, raw)
        return abs(x - point[0]) <= CHECK_LIMIT and abs(y - point[1]) <= CHECK_LIMIT

    def _colors_match(self):
        def page(draw):
            self._text(draw, 24, "Do the colors match their names?")
            swatches = (("RED", NAMED["RED"]), ("GREEN", NAMED["GREEN"]),
                        ("BLUE", NAMED["BLUE"]), ("WHITE", WHITE),
                        ("GRAY", (128, 128, 128)), ("BLACK", BLACK))
            for number, (name, value) in enumerate(swatches):
                x = number * 80
                draw.rectangle((x + 5, 50, x + 75, 160), fill=value, outline=WHITE)
                self._text(draw, 180, name, self.small, x=x + 40)
            self._text(draw, 212, "The page background should be black.", self.small)
        return self.choose(page, ("YES", "NO"), 245) == "YES"

    def _name_patch(self, name, number):
        def page(draw):
            self._text(draw, 20, f"What color is this box?  {number} of 3")
            draw.rectangle((90, 42, 390, 180), fill=NAMED[name], outline=WHITE)
        return self.choose(page, tuple(NAMED), 195)

    def check_color(self):
        """Return the correction to save, or None when none of them helps."""
        saved = panel_config.color()
        self.screen.set_color(saved)
        if self._colors_match():
            return saved
        for _attempt in range(2):
            # Ask about the untouched panel, not one that is already corrected.
            self.screen.set_color(panel_config.NORMAL_COLOR)
            found = solve_color([self._name_patch(name, number) for number, name
                                  in enumerate(("RED", "GREEN", "BLUE"), 1)])
            if found:
                self.screen.set_color(found)
                if self._colors_match():
                    return found
        self.screen.set_color(saved)
        return None

    def run(self):
        """Return True when touch was calibrated and saved."""
        try:
            if not self.calibrate_touch():
                self.message("Touch setup didn't finish",
                             "It will ask again next time.", seconds=4)
                return False
            panel_config.save(touch=self.calibration)
        except NoAnswer:
            print("[setup] No touch received; continuing without setup")
            return False
        try:
            color = self.check_color()
        except NoAnswer:
            print("[setup] Color check skipped")
            self.screen.set_color(panel_config.color())
            return True
        if color is None:
            self.message("Colors still look wrong", "Reboot the Pi and try again.",
                         "If it stays, check the header.", seconds=6)
        else:
            panel_config.save(color=color)
            self.message("Screen setup complete", seconds=1.5)
        return True


def main(argv=None):
    parser = argparse.ArgumentParser(description="Touch and color setup")
    parser.add_argument("--first-run", action="store_true")
    parser.add_argument("--reset", action="store_true")
    options = parser.parse_args(argv)
    if options.reset:
        panel_config.reset()
        print("Screen settings cleared. Restart RaspyJack to run setup again.")
        return 0
    if options.first_run and panel_config.touch():
        return 0
    try:
        touch = Touch()
    except (ImportError, LookupError, OSError) as exc:
        print(f"[setup] Touch setup skipped: {exc}")
        return 0 if options.first_run else 1
    try:
        import LCD_480x320
        screen = LCD_480x320.LCD()
        screen.LCD_Init()
        screen.show_touch_buttons = False
        return 0 if Setup(screen, touch).run() or options.first_run else 1
    finally:
        touch.close()


if __name__ == "__main__":
    sys.exit(main())
