# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""1.2.0 content: new ore, upgrades, artifact, prestige upgrade, achievements."""
import random

import pytest

from neural_miner.config import ACHIEVEMENTS, ARTIFACTS, CONFIG, ORES, PRESTIGE_UPGRADES, UPGRADES
from neural_miner.core import GameState


def test_omega_lattice_defined():
    ore = ORES["omega"]
    assert ore["depth"] == 5000
    assert ore["rarity"] == "exotic"
    assert ore["base_value"] > ORES["singularity"]["base_value"]


def test_exotic_ore_weight_does_not_crash():
    # Regression: the rarity table must cover every configured rarity.
    s = GameState()
    s.depth = 6000
    s.max_depth = 6000
    s.recalculate()
    r = s.mine_blocks(1000, random.Random(0))
    assert r["blocks"] == 1000


def test_omega_ore_obtainable_at_depth():
    s = GameState()
    s.depth = 8000
    s.max_depth = 8000
    s.recalculate()
    s.mine_blocks(200_000, random.Random(1))
    assert "omega" in s.found_ore_types


def test_value_amplifier_scales_ore_value():
    s = GameState()
    s.upgrades["value_amplifier"] = 4
    s.recalculate()
    assert s.calculate_value_mult() == pytest.approx(1 + 4 * 0.15)


def test_value_amplifier_increases_income():
    a = GameState()
    a.recalculate()
    ra = a.mine_blocks(2000, random.Random(2))
    b = GameState()
    b.upgrades["value_amplifier"] = 10
    b.recalculate()
    rb = b.mine_blocks(2000, random.Random(2))
    assert rb["value"] > ra["value"]


def test_overclock_scales_auto_speed():
    s = GameState()
    s.upgrades["auto_mine"] = 4
    s.upgrades["overclock"] = 2
    s.recalculate()
    base = 4 * CONFIG["auto_base_rate"] * s.hash_power
    assert s.auto_mine_rate == pytest.approx(base * (1 + 2 * 0.25))


def test_resonant_geode_scales_depth_bonus():
    s = GameState()
    s.upgrades["cooling"] = 5
    s.artifacts["resonant_geode"] = 2
    s.recalculate()
    cooling = 1 + 5 * CONFIG["cooling_depth_bonus"]
    geode = 1 + 2 * CONFIG["artifact_effects"]["resonant_geode"]
    assert s.calculate_depth_bonus() == pytest.approx(cooling * geode)


def test_geode_increases_depth_gain():
    a = GameState()
    a.recalculate()
    ra = a.mine_blocks(1000, random.Random(3))
    b = GameState()
    b.artifacts["resonant_geode"] = 10
    b.recalculate()
    rb = b.mine_blocks(1000, random.Random(3))
    assert rb["depth"] > ra["depth"]


def test_momentum_scales_depth_bonus():
    s = GameState()
    s.prestige_upgrades["momentum"] = 3
    s.recalculate()
    assert s.calculate_depth_bonus() == pytest.approx((1 + 3 * 0.20))


def test_buy_momentum_prestige_upgrade():
    s = GameState()
    s.prestige_points = 100
    assert s.buy_prestige_upgrade("momentum")
    assert s.prestige_upgrades["momentum"] == 1


def test_new_achievements_trigger():
    s = GameState()
    s.max_depth = 5000
    s.artifacts_found = 30
    s.total_prestiges = 5
    s.lifetime_credits = 2_000_000_000
    unlocked = s.check_achievements()
    assert {"trench", "relic_hunter", "cycle_master", "billionaire"} <= set(unlocked)
    for key in ("trench", "relic_hunter", "cycle_master", "billionaire"):
        assert s.achievements[key]
        assert s.credits >= ACHIEVEMENTS[key]["reward"]


def test_relic_hunter_requires_total_artifacts():
    s = GameState()
    s.artifacts_found = 10
    assert "relic_hunter" not in s.check_achievements()


def test_rare_blocks_tracked():
    s = GameState()
    s.upgrades["scanner"] = 20  # near-certain rare chance
    s.recalculate()
    assert s.rare_blocks == 0
    s.mine_blocks(5000, random.Random(4))
    assert s.rare_blocks > 0


def test_rare_blocks_survives_save_roundtrip(tmp_path):
    from neural_miner.save import load_state, save_state

    s = GameState()
    s.rare_blocks = 123
    save_state(s, tmp_path / "save.json")
    loaded, status = load_state(tmp_path / "save.json")
    assert status == "loaded"
    assert loaded.rare_blocks == 123


def test_legacy_save_without_rare_blocks(tmp_path):
    import json

    from neural_miner.save import load_state

    data = GameState().to_dict()
    del data["rare_blocks"]
    path = tmp_path / "old.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    loaded, status = load_state(path)
    assert status == "loaded"
    assert loaded.rare_blocks == 0


def test_new_content_data_consistency():
    # Every achievement, artifact, and upgrade registered in state defaults.
    s = GameState()
    for key in ACHIEVEMENTS:
        assert key in s.achievements
    for key in ARTIFACTS:
        assert key in s.artifacts
    for key in UPGRADES:
        assert key in s.upgrades
    for key in PRESTIGE_UPGRADES:
        assert key in s.prestige_upgrades
    for key in ORES:
        assert key in s.ores
