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
    import neural_miner.core as core
    import neural_miner.tui as tui

    save = tmp_path / "save.json"
    monkeypatch.setattr(core, "SAVE_PATH", save)
    monkeypatch.setattr(tui, "SAVE_PATH", save)
    monkeypatch.delenv("NEURAL_MINER_ASCII", raising=False)
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("COLORTERM", raising=False)
    # Reset mutable module globals between tests.
    monkeypatch.setattr(tui, "ASCII_MODE", False)
    monkeypatch.setattr(tui, "P", tui.BASE_PALETTE.copy())
    yield save
