#!/usr/bin/env python3
"""
RaspyJack Payload -- Screen Setup
=================================
Calibrates touch and checks the panel's colors. RaspyJack runs the same setup
once on its first start; use this to repeat it.
"""
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import display_setup

if __name__ == "__main__":
    display_setup.main([])
