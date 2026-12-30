"""The panel's pins must never reach the real GPIO library."""
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FAKE = textwrap.dedent('''
    from RPi._GPIO import *
    calls = []
    def getmode(): return mode[0]
    def setmode(m): mode[0] = m
    def setup(c, d, pull_up_down=20, initial=-1): calls.append(("setup", c))
    def output(c, v): calls.append(("output", c, v))
    def input(c): return 0
    def cleanup(c=None): calls.append(("cleanup", c))
    def add_event_detect(c, e, **k): calls.append(("event", c))
    def wait_for_edge(c, e, **k): calls.append(("wait", c)); return c
    class PWM:
        def __init__(self, c, f): calls.append(("pwm", c))
''')


def run(tmp_path, code, **env):
    system = tmp_path / "dist-packages"
    (system / "RPi" / "GPIO").mkdir(parents=True)
    (system / "RPi" / "__init__.py").write_text("")
    (system / "RPi" / "_GPIO.py").write_text(
        "BCM, BOARD, IN, OUT, HIGH, LOW, PUD_UP, FALLING = 11, 10, 1, 0, 1, 0, 22, 32\nmode = [None]\n")
    (system / "RPi" / "GPIO" / "__init__.py").write_text(FAKE)
    code = "import RPi.GPIO as GPIO\ncalls = GPIO._real.calls\n" + textwrap.dedent(code)
    result = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, text=True, capture_output=True,
                            env={**os.environ, "PYTHONPATH": os.pathsep.join((str(ROOT), str(system))), **env})
    assert result.returncode == 0, result.stderr


def test_old_buttons_leave_the_panel_alone(tmp_path):
    run(tmp_path, '''
        GPIO.setmode(GPIO.BCM)
        for pin in (6, 19, 5, 26, 13, 21, 20, 16):
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        assert calls == [("setup", 19), ("setup", 26)], calls
        assert GPIO.input(13) == GPIO.HIGH and GPIO.input(19) == GPIO.LOW
    ''')


def test_other_calls_lists_and_board_numbers(tmp_path):
    run(tmp_path, '''
        GPIO.setmode(GPIO.BCM)
        GPIO.setup([5, 25], GPIO.OUT); GPIO.output((18, 25), (1, 0)); GPIO.output(24, 1)
        GPIO.cleanup([5, 25]); GPIO.cleanup(16)
        GPIO.add_event_detect(16, GPIO.FALLING, callback=print, bouncetime=9)
        GPIO.PWM(18, 1000).start(50)
        assert GPIO.wait_for_edge(16, GPIO.FALLING, timeout=10) is None
        assert calls == [("setup", [25]), ("output", 25, 0), ("cleanup", [25])], calls
        calls.clear(); GPIO.setmode(GPIO.BOARD)
        GPIO.setup(29, GPIO.IN); GPIO.setup(22, GPIO.IN)      # GPIO 5 and 25
        assert calls == [("setup", 22)], calls
    ''')


def test_guard_can_be_switched_off(tmp_path):
    run(tmp_path, 'GPIO.setmode(GPIO.BCM); GPIO.setup(16, GPIO.IN); assert calls == [("setup", 16)]',
        RJ_PANEL_GUARD="0")


def test_the_overlay_pins_are_all_covered():
    text = (ROOT / "RPi" / "GPIO.py").read_text()
    line = text[text.index("PANEL_PINS = "):text.index("_GUARD =")]
    scope = {}
    exec(line, scope)
    assert {*range(9), *range(12, 18), *range(20, 25), 18, 27} <= scope["PANEL_PINS"]
    assert not {19, 25, 26} & scope["PANEL_PINS"]
