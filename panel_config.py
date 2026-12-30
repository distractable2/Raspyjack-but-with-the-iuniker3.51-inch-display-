"""Per-device screen settings saved by display_setup.py.

config/display.json, which is not tracked by git:
    {"touch":  {"swap_xy": true, "x": [left, right], "y": [top, bottom]},
     "color": {"order": [0, 1, 2], "invert": false}}
"touch" holds the raw touch readings at the edges of the screen. "color" says
how to rearrange red, green and blue before they are sent to the panel.
"""
import json
import os
import tempfile

PATH = os.environ.get("RJ_DISPLAY_CONFIG") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "config", "display.json")
NORMAL_COLOR = {"order": [0, 1, 2], "invert": False}


def _pair(value):
    first, last = (int(v) for v in value)
    if first == last:
        raise ValueError("empty touch range")
    return [first, last]


def _load():
    try:
        with open(PATH, encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def touch():
    """Saved touch calibration, or None when missing or unusable."""
    try:
        saved = _load()["touch"]
        return {"swap_xy": bool(saved["swap_xy"]),
                "x": _pair(saved["x"]), "y": _pair(saved["y"])}
    except (KeyError, TypeError, ValueError):
        return None


def color():
    """Saved color correction, or no correction."""
    try:
        saved = _load()["color"]
        order = [int(v) for v in saved["order"]]
        if sorted(order) != [0, 1, 2]:
            raise ValueError("bad color order")
        return {"order": order, "invert": bool(saved["invert"])}
    except (KeyError, TypeError, ValueError):
        return dict(NORMAL_COLOR)


def save(**sections):
    """Update the named sections without risking a half-written file."""
    data = {**_load(), **sections}
    folder = os.path.dirname(PATH)
    os.makedirs(folder, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=folder, prefix=".display-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump(data, out, indent=2)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, PATH)
    except BaseException:
        os.unlink(temporary)
        raise


def reset():
    try:
        os.unlink(PATH)
    except FileNotFoundError:
        pass
