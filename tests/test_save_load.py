# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Save/load round-trips, nested-settings merge, corruption recovery."""
import json
import os

import pytest

from neural_miner.config import CONFIG
from neural_miner.core import GameState
from neural_miner.save import load_state, save_state


def test_roundtrip_basic(tmp_path):
    p = tmp_path / "save.json"
    s = GameState()
    s.credits = 12345.5
    s.depth = 42.0
    s.max_depth = 99.0
    s.upgrades["drill_power"] = 7
    s.prestige_points = 11
    s.found_ore_types = {"neuralite", "quantum"}
    save_state(s, p)
    loaded, status = load_state(p)
    assert status == "loaded"
    assert loaded.credits == 12345.5
    assert loaded.depth == 42.0
    assert loaded.upgrades["drill_power"] == 7
    assert loaded.prestige_points == 11
    assert loaded.found_ore_types == {"neuralite", "quantum"}


def test_load_missing_file_returns_new(tmp_path):
    p = tmp_path / "nope.json"
    state, status = load_state(p)
    assert status == "new"
    assert state.credits == 0


def test_save_version_written(tmp_path):
    p = tmp_path / "save.json"
    save_state(GameState(), p)
    data = json.loads(p.read_text())
    assert data["version"] == CONFIG["save_version"]


def test_no_tmp_file_left_behind(tmp_path):
    p = tmp_path / "save.json"
    save_state(GameState(), p)
    assert not (tmp_path / "save.json.tmp").exists()


def test_from_dict_ignores_unknown_keys():
    s = GameState.from_dict({"credits": 5, "nonexistent_field": 999, "version": 1})
    assert s.credits == 5


def test_from_dict_partial_nested_merge():
    # A save that only has some upgrade keys keeps defaults for the rest.
    s = GameState.from_dict({"upgrades": {"drill_power": 4}})
    assert s.upgrades["drill_power"] == 4
    assert s.upgrades["cooling"] == 0  # default retained


def test_from_dict_settings_merge():
    s = GameState.from_dict({"settings": {"theme": "high-contrast"}})
    assert s.settings["theme"] == "high-contrast"
    assert s.settings["autosave_interval"] == 30  # default


def test_from_dict_invalid_root_raises():
    with pytest.raises(ValueError):
        GameState.from_dict([1, 2, 3])


def test_from_dict_invalid_table_raises():
    with pytest.raises(ValueError):
        GameState.from_dict({"upgrades": "not a dict"})


def test_from_dict_found_ore_types_filtered():
    s = GameState.from_dict({"found_ore_types": ["neuralite", "bogus_ore", "quantum"]})
    assert s.found_ore_types == {"neuralite", "quantum"}


def test_from_dict_recalculates():
    s = GameState.from_dict({"upgrades": {"drill_power": 10}})
    assert s.hash_power == pytest.approx(2.0)


def test_corrupt_save_backed_up(tmp_path):
    p = tmp_path / "save.json"
    p.write_text("{ this is not json ")
    state, status = load_state(p)
    assert "Load failed" in status
    assert state.credits == 0
    # original moved aside to .corrupt
    assert not p.exists()
    backups = list(tmp_path.glob("save.json.corrupt*"))
    assert len(backups) == 1
    assert backups[0].read_text() == "{ this is not json "


def test_corrupt_then_new_save_works(tmp_path):
    p = tmp_path / "save.json"
    p.write_text("garbage")
    load_state(p)  # backs up
    save_state(GameState(), p)
    state, status = load_state(p)
    assert status == "loaded"


def test_second_corrupt_backup_unique(tmp_path):
    p = tmp_path / "save.json"
    p.write_text("bad1")
    load_state(p)
    p.write_text("bad2")
    load_state(p)
    backups = list(tmp_path.glob("save.json.corrupt*"))
    assert len(backups) == 2


def test_atomic_replace_preserves_prior_save(tmp_path):
    p = tmp_path / "save.json"
    s = GameState()
    s.credits = 100
    save_state(s, p)
    first = p.read_text()
    s.credits = 200
    save_state(s, p)
    assert p.read_text() != first
    loaded, _ = load_state(p)
    assert loaded.credits == 200


def test_last_save_timestamp_updated(tmp_path):
    p = tmp_path / "save.json"
    s = GameState()
    save_state(s, p, now=1234567890.0)
    assert s.last_save == 1234567890.0
    data = json.loads(p.read_text())
    assert data["last_save"] == 1234567890.0
