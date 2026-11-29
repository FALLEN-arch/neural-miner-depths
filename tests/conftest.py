# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Shared fixtures for Neural Miner tests."""
import os
import sys

import pytest

# Ensure the package is importable regardless of pytest's rootdir handling.
_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)


@pytest.fixture(autouse=True)
def _isolate_save(tmp_path, monkeypatch):
    """Point every test at a throwaway save path and neutralize env overrides."""
    import neural_miner.save as save
    import neural_miner.tui.game as game
    import neural_miner.tui.theme as theme

    path = tmp_path / "save.json"
    monkeypatch.setattr(save, "SAVE_PATH", path)
    monkeypatch.setattr(game, "SAVE_PATH", path)
    monkeypatch.delenv("NEURAL_MINER_ASCII", raising=False)
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("COLORTERM", raising=False)
    # Reset mutable module globals between tests.
    monkeypatch.setattr(theme, "ASCII_MODE", False)
    # Restore the palette in place: other modules hold a `from .theme import P`
    # binding, so rebinding theme.P would leave them on the stale dict.
    original = dict(theme.P)
    yield path
    theme.P.clear()
    theme.P.update(original)
