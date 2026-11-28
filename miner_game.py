#!/usr/bin/env python3
"""Backwards-compatible launcher. The real code lives in the neural_miner package.

Run the game any of these ways:
    python miner_game.py
    python -m neural_miner
    python neural_miner/tui.py
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from neural_miner.tui import main

if __name__ == "__main__":
    main()
