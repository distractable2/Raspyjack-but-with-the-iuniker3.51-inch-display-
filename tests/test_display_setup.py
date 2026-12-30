"""Screen setup against simulated panels. Needs numpy and Pillow, no hardware."""
import itertools
import sys
from pathlib import Path

import pytest
from PIL import ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import display_setup as ds
import panel_config

ORIENTATIONS = list(itertools.product((False, True), repeat=3))
PANELS = list(itertools.product(itertools.permutations(range(3)), (False, True)))


@pytest.fixture(autouse=True)
def device(tmp_path, monkeypatch):
    monkeypatch.setattr(panel_config, "PATH", str(tmp_path / "config" / "display.json"))
    monkeypatch.setattr(ds, "_font", lambda size: ImageFont.load_default(size))
    monkeypatch.setattr(ds.time, "sleep", lambda _s: None)


def raw_for(point, orientation, jitter=0):
    """What a touch controller mounted this way reports for a screen point."""
    swap, flip_x, flip_y = orientation
    x = 250 + point[0] / 479 * 3600
    y = 300 + point[1] / 319 * 3500
    x, y = (4095 - x if flip_x else x) + jitter, (4095 - y if flip_y else y) - jitter
    return (y, x) if swap else (x, y)


class Panel:
    """A screen with its own color wiring, and the person looking at it."""

    def __init__(self, order=(0, 1, 2), invert=False, tint=False):
        self.order, self.invert, self.tint = order, invert, tint
        self.color, self.image = panel_config.NORMAL_COLOR, None

    def set_color(self, color):
        self.color = color

    def LCD_ShowImage(self, image, *_):
        self.image = image

    def seen(self, x, y):
        pixel = self.image.getpixel((x, y))
        if self.color["invert"]:
            pixel = [255 - v for v in pixel]
        pixel = [pixel[i] for i in self.color["order"]]        # RaspyJack
        pixel = [pixel[i] for i in self.order]                  # the hardware
        if self.invert:
            pixel = [255 - v for v in pixel]
        if self.tint:
            pixel[1] = 255
        return tuple(pixel)


class Person(ds.Setup):
    """Answers truthfully from what the panel really shows."""

    def __init__(self, screen, orientation, jitter=0):
        super().__init__(screen, self)
        self.orientation, self.jitter, self.aim, self.taps = orientation, jitter, None, 0
        self.gone_after = None

    def tap(self, _timeout):
        self.taps += 1
        if self.gone_after is not None and self.taps > self.gone_after:
            return None
        return raw_for(self.aim, self.orientation, self.jitter)

    def _target(self, point, *text):
        self.aim = point
        return super()._target(point, *text)

    def choose(self, draw_page, options, top):
        self._pending = (options, top)
        return super().choose(draw_page, options, top)

    def _show(self, image):
        super()._show(image)
        pending, self._pending = getattr(self, "_pending", None), None
        if not pending:
            return
        options, top = pending
        if options == ("YES", "NO"):
            want = ((255, 0, 0), (0, 255, 0), (0, 0, 255),
                    (255, 255, 255), (128, 128, 128), (0, 0, 0))
            ok = all(max(abs(a - b) for a, b in zip(self.screen.seen(20 + i * 80, 100), w)) < 3
                     for i, w in enumerate(want))
            answer = "YES" if ok else "NO"
        else:
            answer = {v: k for k, v in ds.NAMED.items()}.get(self.screen.seen(240, 100), "YELLOW")
        columns = min(3, len(options))
        n = options.index(answer)
        self.aim = ((n % columns) * 480 // columns + 240 // columns, top + (n // columns) * 58 + 29)


@pytest.mark.parametrize("orientation", ORIENTATIONS)
@pytest.mark.parametrize("jitter", (0, 60))
def test_every_touch_orientation(orientation, jitter):
    assert Person(Panel(), orientation, jitter).run()
    saved = panel_config.touch()
    for point in ((0, 0), (479, 0), (479, 319), (0, 319), (240, 295), (30, 300)):
        x, y = ds.to_pixel(saved, raw_for(point, orientation))
        assert abs(x - point[0]) <= 10 and abs(y - point[1]) <= 10


@pytest.mark.parametrize("order,invert", PANELS)
def test_every_color_arrangement_is_corrected(order, invert):
    panel = Panel(order, invert)
    assert Person(panel, (False, False, False)).run()
    panel.set_color(panel_config.color())
    for value in ((255, 0, 0), (5, 255, 0), (20, 20, 148), (0, 0, 0)):
        panel.image = ds.Image.new("RGB", (2, 2), value)
        assert panel.seen(0, 0) == value


def test_tint_from_stolen_pins_is_not_hidden_by_a_color_setting():
    assert Person(Panel(tint=True), (True, True, False)).run()
    assert panel_config.touch() and panel_config.color() == panel_config.NORMAL_COLOR


def test_nobody_there_saves_nothing_and_asks_again():
    person = Person(Panel(), (False, False, False))
    person.gone_after = 2
    assert person.run() is False and panel_config.touch() is None


def test_leaving_during_color_check_keeps_touch():
    person = Person(Panel(), (True, False, False))
    person.gone_after = 6
    assert person.run() and panel_config.touch()


def test_same_spot_or_random_taps_are_rejected():
    assert ds.solve_touch([(2000, 2000)] * 4) is None
    assert ds.solve_touch([(300, 300), (3700, 3600), (3500, 400), (500, 3800)]) is None


@pytest.mark.parametrize("text", ("", "[]", "{", '{"touch": 5, "color": {"order": [0,0,1]}}',
                                  '{"touch": {"swap_xy": true, "x": [5,5], "y": [1,2]}}'))
def test_damaged_settings_fall_back(text):
    Path(panel_config.PATH).parent.mkdir()
    Path(panel_config.PATH).write_text(text)
    assert panel_config.touch() is None
    assert panel_config.color() == panel_config.NORMAL_COLOR


def test_first_run_does_nothing_once_calibrated(monkeypatch):
    panel_config.save(touch={"swap_xy": True, "x": [1, 2], "y": [3, 4]})
    monkeypatch.setattr(ds, "Touch", lambda: pytest.fail("asked again"))
    assert ds.main(["--first-run"]) == 0


def test_real_driver_applies_the_saved_color(monkeypatch):
    numpy = pytest.importorskip("numpy")
    import LCD_480x320 as lcd
    red = ds.Image.new("RGB", (1, 1), (255, 0, 0))
    def value(order, invert):
        monkeypatch.setattr(lcd, "_color", {"order": order, "invert": invert})
        return int(numpy.frombuffer(lcd._pil_to_rgb565(red), "<u2")[0])
    assert value([0, 1, 2], False) == 0xF800
    assert value([2, 1, 0], False) == 0x001F
    assert value([0, 1, 2], True) == 0x07FF


def test_kernel_events_become_one_tap(monkeypatch):
    from types import SimpleNamespace as NS
    codes = NS(EV_SYN=0, EV_KEY=1, EV_ABS=3, ABS_X=0, ABS_Y=1, BTN_TOUCH=330)
    event = lambda kind, code, value: NS(type=kind, code=code, value=value)
    sync = event(0, 0, 0)
    batch = [event(3, 0, 900), sync,                                   # hover noise
             event(1, 330, 1), event(3, 0, 1000), event(3, 1, 2000), sync,
             event(3, 0, 1010), sync, event(3, 0, 4000), sync,         # lift-off spike
             event(3, 0, 1005), sync, event(3, 0, 1008), sync, event(1, 330, 0), sync]
    queue = [batch]
    touch = object.__new__(ds.Touch)
    touch.codes = codes
    touch.device = NS(fd=0, read=lambda: queue.pop(), absinfo=lambda _c: NS(value=5))
    calls = iter([False, True])
    monkeypatch.setattr(ds.select, "select", lambda *_: ([0] if next(calls) else [], [], []))
    assert touch.tap(5) == (1008, 2000)


def test_menu_touch_uses_the_saved_calibration():
    """rj_input opens sockets and devices on import, so check it separately."""
    import subprocess
    panel_config.save(touch={"swap_xy": False, "x": [3900, 200], "y": [150, 3800]})
    code = ("import threading; threading.Thread.start = lambda self: None\n"
            "import rj_input as r; r._load_touch_calibration()\n"
            "assert (r._touch_swap_xy, r._touch_cal_x, r._touch_cal_y) == "
            "(False, (3900, 200), (150, 3800))\n"
            "r.restart_listener(); assert not r._touch_cal_loaded\n")
    env = {**ds.sys.modules["os"].environ, "RJ_DISPLAY_CONFIG": panel_config.PATH}
    result = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True,
                            cwd=Path(__file__).resolve().parent.parent)
    assert result.returncode == 0, result.stderr
