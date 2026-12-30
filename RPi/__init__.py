"""Loads the system RPi package, with RaspyJack's guarded GPIO module in front.

See RPi/GPIO.py for why this exists.
"""
import os
import sys

_HERE = os.path.dirname(os.path.realpath(__file__))
REAL_DIRS = []
for _entry in sys.path:
    _candidate = os.path.join(_entry or os.getcwd(), "RPi")
    if os.path.isdir(_candidate) and os.path.realpath(_candidate) != _HERE:
        if _candidate not in REAL_DIRS:
            REAL_DIRS.append(_candidate)
# Our folder stays first; the rest lets the real library find its own parts.
__path__ = [_HERE] + REAL_DIRS
