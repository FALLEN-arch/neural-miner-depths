# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Command-line entry point: argparse flags and game launch."""

import argparse
import sys
import time

from .save import SAVE_PATH
from .tui.game import MinerGame


def main(argv=None):
    parser = argparse.ArgumentParser(description="Neural Miner: Depths — a terminal idle mining game")
    parser.add_argument("--ascii", action="store_true", help="use ASCII-only glyphs (also NEURAL_MINER_ASCII=1)")
    parser.add_argument("--reset", action="store_true",
                        help="start a new game; the existing save is kept as a .backup-<ts> file")
    args = parser.parse_args(argv)
    if args.reset:
        save = SAVE_PATH
        if save.exists():
            backup = save.with_name(f"{save.name}.backup-{int(time.time())}")
            try:
                save.replace(backup)
                print(f"Previous save kept at {backup}")
            except OSError as e:
                print(f"Could not move save aside: {e}", file=sys.stderr)
                return 1
        else:
            print("No save found; starting fresh.")
    game = MinerGame(ascii_mode=True if args.ascii else None)
    game.run()


if __name__ == "__main__":
    main()
