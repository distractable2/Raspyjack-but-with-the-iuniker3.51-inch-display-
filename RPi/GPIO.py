"""RPi.GPIO with the DPI panel's pins protected.

The iUniker panel uses most of the header for color data. RaspyJack and its
payloads were written for a HAT with buttons on GPIO 5, 6, 13, 16, 20 and 21, and
calling GPIO.setup() on those takes them away from the panel: black turns green.

This module passes everything through to the system RPi.GPIO except for pins the
panel or its touch controller uses. Those are left alone and read as "not
pressed". GPIO 19, 25 and 26 are free and work normally.

Set RJ_PANEL_GUARD=0 to turn the protection off.
"""
import importlib.util
import os
import sys
import time

from RPi import REAL_DIRS


def _load_real():
    for folder in REAL_DIRS:
        package = os.path.join(folder, "GPIO", "__init__.py")
        module = os.path.join(folder, "GPIO.py")
        if os.path.isfile(package):
            path, search = package, [os.path.dirname(package)]
        elif os.path.isfile(module):
            path, search = module, None
        else:
            continue
        name = "RPi._system_GPIO"
        spec = importlib.util.spec_from_file_location(
            name, path, submodule_search_locations=search)
        loaded = importlib.util.module_from_spec(spec)
        sys.modules[name] = loaded
        try:
            spec.loader.exec_module(loaded)
        except BaseException:
            sys.modules.pop(name, None)
            raise
        return loaded
    raise ImportError("The system RPi.GPIO library is not installed "
                      "(sudo apt install python3-rpi.gpio)")


_real = _load_real()
globals().update({k: v for k, v in vars(_real).items() if not k.startswith("_")})

# DPI sync + RGB565 data, SPI0 (touch), backlight, touch interrupt.
PANEL_PINS = frozenset([*range(0, 9), *range(12, 18), *range(20, 25),
                        9, 10, 11, 18, 27])
_GUARD = os.environ.get("RJ_PANEL_GUARD", "1") != "0"
_BOARD_TO_BCM = {
    3: 2, 5: 3, 7: 4, 8: 14, 10: 15, 11: 17, 12: 18, 13: 27, 15: 22, 16: 23,
    18: 24, 19: 10, 21: 9, 22: 25, 23: 11, 24: 8, 26: 7, 27: 0, 28: 1, 29: 5,
    31: 6, 32: 12, 33: 13, 35: 19, 36: 16, 37: 26, 38: 20, 40: 21,
}


def _is_panel(channel):
    if not _GUARD:
        return False
    if _real.getmode() == _real.BOARD:
        channel = _BOARD_TO_BCM.get(channel, channel)
    return channel in PANEL_PINS


def _split(channel):
    """Return (channels that are safe to use, whether a list was given)."""
    many = isinstance(channel, (list, tuple))
    return [c for c in (channel if many else [channel]) if not _is_panel(c)], many


def setup(channel, direction, *args, **kwargs):
    initial = kwargs.get("initial")
    if isinstance(channel, (list, tuple)) and isinstance(initial, (list, tuple)):
        for one, value in zip(channel, initial):
            setup(one, direction, *args, **{**kwargs, "initial": value})
        return
    safe, many = _split(channel)
    if safe:
        _real.setup(safe if many else safe[0], direction, *args, **kwargs)


def output(channel, value):
    if isinstance(channel, (list, tuple)) and isinstance(value, (list, tuple)):
        for one, level in zip(channel, value):
            output(one, level)
        return
    safe, many = _split(channel)
    if safe:
        _real.output(safe if many else safe[0], value)


def input(channel):  # noqa: A001 - same name as the library's function
    return _real.HIGH if _is_panel(channel) else _real.input(channel)


def cleanup(channel=None):
    if channel is None:
        _real.cleanup()             # only touches channels set up through it
        return
    safe, many = _split(channel)
    if safe:
        _real.cleanup(safe if many else safe[0])


def add_event_detect(channel, *args, **kwargs):
    if not _is_panel(channel):
        _real.add_event_detect(channel, *args, **kwargs)


def add_event_callback(channel, *args, **kwargs):
    if not _is_panel(channel):
        _real.add_event_callback(channel, *args, **kwargs)


def remove_event_detect(channel, *args, **kwargs):
    if not _is_panel(channel):
        _real.remove_event_detect(channel, *args, **kwargs)


def event_detected(channel):
    return False if _is_panel(channel) else _real.event_detected(channel)


def wait_for_edge(channel, edge, bouncetime=None, timeout=None):
    if not _is_panel(channel):
        kwargs = {k: v for k, v in (("bouncetime", bouncetime),
                                    ("timeout", timeout)) if v is not None}
        return _real.wait_for_edge(channel, edge, **kwargs)
    if timeout is not None:
        time.sleep(timeout / 1000)
        return None
    while True:                     # a pin that never changes
        time.sleep(1)


class _NoPWM:
    def __init__(self, *_args):
        pass

    def start(self, *_args):
        pass

    stop = ChangeDutyCycle = ChangeFrequency = start


def PWM(channel, frequency):
    return _NoPWM() if _is_panel(channel) else _real.PWM(channel, frequency)
