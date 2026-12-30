"""One touch must press one button. Uses readings recorded on a real panel."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import threading
_start, threading.Thread.start = threading.Thread.start, lambda self: None
import rj_input as rj          # normally starts listeners on import
threading.Thread.start = _start

BAR = ["KEY1_PIN", "KEY_LEFT_PIN", "KEY_UP_PIN", "KEY_PRESS_PIN",
       "KEY_DOWN_PIN", "KEY_RIGHT_PIN", "KEY2_PIN", "KEY3_PIN"]


def play(points, step=0.012, tap=None, start=0.0, hold=0.0):
    tap = tap or rj._Tap(rj._zone_for_pixel)
    now, out = start, []
    tap.press(now)
    for point in points:
        tap.move(*point)
        out.append(tap.tick(now))
        now += step
    end = now + hold
    while now < end:
        out.append(tap.tick(now))
        now += 0.02
    out.append(tap.release(now))
    return [b for b in out if b], tap, now


@pytest.mark.parametrize("number,name", list(enumerate(BAR)))
def test_middle_of_each_button_and_just_above_it(number, name):
    x = number * 60 + 30
    for y in (319, 295, 271, 262, 245):
        assert play([(x, y)] * 9)[0] == [name]


def test_drifting_off_the_button_still_presses_one():
    points = [(225, 290), (228, 290), (231, 288), (229, 289), (240, 285), (255, 280), (270, 275)]
    assert play(points)[0] == ["KEY_PRESS_PIN"]


def test_a_bad_first_reading_is_outvoted():
    assert play([(300, 200), (212, 290), (210, 291), (211, 290), (211, 290)])[0] == ["KEY_PRESS_PIN"]


def test_long_press_does_not_repeat_ok_or_k3():
    for x, name in ((210, "KEY_PRESS_PIN"), (450, "KEY3_PIN")):
        assert play([(x, 295)] * 5, hold=2.0)[0] == [name]


def test_holding_an_arrow_scrolls_after_a_pause():
    assert play([(270, 295)] * 5, hold=0.35)[0] == ["KEY_DOWN_PIN"]
    assert 4 <= len(play([(270, 295)] * 5, hold=1.2)[0]) <= 7


def test_flicker_is_one_tap_but_two_taps_are_two():
    first, tap, end = play([(270, 295)] * 6)
    again, tap, end = play([(150, 295)] * 6, tap=tap, start=end + 0.03)
    assert first == ["KEY_DOWN_PIN"] and again == []
    third, _, _ = play([(270, 295)] * 6, tap=tap, start=end + 0.12)
    assert third == ["KEY_DOWN_PIN"]


def test_very_short_tap_still_counts():
    assert play([(270, 295)])[0] == ["KEY_DOWN_PIN"]


def test_no_hidden_buttons_and_no_guessing_on_a_line():
    assert play([(240, 100)] * 6)[0] == [] and play([(240, 220)] * 6)[0] == []
    assert play([(240, 295)] * 6)[0] == []


def test_message_boxes_accept_a_tap_anywhere(monkeypatch):
    monkeypatch.setattr(rj, "tap_anywhere", True)
    assert play([(240, 190)] * 6)[0] == ["KEY_PRESS_PIN"]


@pytest.mark.parametrize("raw,name", [((1355, 3429), "KEY_UP_PIN"), ((2323, 3530), "KEY_DOWN_PIN"),
                                      ((917, 3537), "KEY_LEFT_PIN"), ((3758, 3630), "KEY3_PIN")])
def test_recorded_taps_from_the_real_panel(monkeypatch, raw, name):
    monkeypatch.setattr(rj, "_touch_swap_xy", False)
    monkeypatch.setattr(rj, "_touch_cal_x", (195, 4000))
    monkeypatch.setattr(rj, "_touch_cal_y", (250, 3820))
    assert rj._zone_for_pixel(*rj._to_pixel(*raw)) == name


def test_every_payload_the_menu_names_exists():
    import re
    root = Path(rj.__file__).parent
    source = (root / "raspyjack.py").read_text(encoding="utf-8")
    names = re.findall(r'exec_payload[(,]\s*"([^"]+)"', source)
    assert len(names) >= 3
    for name in names:
        assert (root / "payloads" / (name.removesuffix(".py") + ".py")).is_file(), name


def test_listener_from_kernel_events_to_menu(monkeypatch):
    from types import SimpleNamespace as NS
    codes = NS(EV_SYN=0, EV_KEY=1, EV_ABS=3, ABS_X=0, ABS_Y=1, BTN_TOUCH=330)
    monkeypatch.setitem(sys.modules, "evdev", NS(ecodes=codes))
    event = lambda kind, code, value: NS(type=kind, code=code, value=value)
    batches = []
    for x in (2323, 3758):          # DOWN then K3; Y never changes, so it isn't sent
        batches += [[event(1, 330, 1), event(3, 0, x), event(0, 0, 0)],
                    [event(3, 0, x + 8), event(0, 0, 0)], [event(1, 330, 0), event(0, 0, 0)]]

    class Device:
        fd, path = 0, "test"
        grab = ungrab = lambda self: None
        absinfo = lambda self, code: NS(value=3530)
        def read(self):
            if not batches:
                raise OSError("unplugged")
            rj.time.sleep(0.08)      # a realistic gap between taps
            return batches.pop(0)

    monkeypatch.setattr(rj, "_find_touch_device", Device)
    monkeypatch.setattr(rj, "_load_touch_calibration", lambda: None)
    monkeypatch.setattr(rj, "_touch_swap_xy", False)
    monkeypatch.setattr(rj, "_touch_cal_x", (195, 4000))
    monkeypatch.setattr(rj, "_touch_cal_y", (250, 3820))
    monkeypatch.setattr(rj.select, "select", lambda *_: ([0], [], []))
    rj._touch_listen()
    assert [rj.get_virtual_button() for _ in range(3)] == ["KEY_DOWN_PIN", "KEY3_PIN", None]


def test_wifi_manager_responds_to_touch(monkeypatch):
    import types
    for name in ("LCD_480x320", "LCD_Config", "RPi", "RPi.GPIO", "wifi_manager"):
        monkeypatch.setitem(sys.modules, name, types.ModuleType(name))
    sys.modules["RPi"].GPIO = types.SimpleNamespace(input=lambda _pin: 1)
    sys.modules["wifi_manager"].WiFiManager = object
    monkeypatch.syspath_prepend(str(Path(rj.__file__).parent / "wifi"))
    import wifi_lcd_interface as wifi
    screen = object.__new__(wifi.WiFiLCDInterface)
    screen.buttons = {"UP": 6}
    rj._q.put("KEY_PRESS_PIN")
    assert wifi.LCD_AVAILABLE and screen.check_buttons() == "CENTER" and screen.check_buttons() is None
