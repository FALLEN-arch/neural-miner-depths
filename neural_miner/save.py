# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Atomic save/load with versioning, corrupt-file backup, and legacy migration."""

import json
import os
import time
from pathlib import Path
from typing import Optional, Tuple

from .config import CONFIG
from .core.state import GameState

SAVE_PATH = Path.home() / ".neural_miner_save.json"


def save_state(state: GameState, path=None, now: Optional[float] = None) -> None:
    """Atomically persist a save; a partial write never replaces a valid save."""
    path = Path(path) if path is not None else SAVE_PATH
    state.last_save = time.time() if now is None else now
    temporary = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with temporary.open("w", encoding="utf-8") as handle:
            json.dump(state.to_dict(), handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def load_state(path=None) -> Tuple[GameState, str]:
    """Load legacy/partial saves, ignore extra keys, and preserve corrupt files."""
    path = Path(path) if path is not None else SAVE_PATH
    if not path.exists():
        return GameState(), "new"
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return GameState.from_dict(data), "loaded"
    except Exception as exc:
        backup = path.with_name(path.name + ".corrupt")
        if backup.exists():
            backup = path.with_name(path.name + f".corrupt-{time.time_ns()}")
        try:
            os.replace(path, backup)
            return GameState(), f"Load failed: {exc}. Corrupt save backed up to {backup.name}"
        except OSError:
            return GameState(), f"Load failed: {exc}. Could not back up corrupt save"
