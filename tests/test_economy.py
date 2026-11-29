# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Economy math: derived stats, upgrades, expected-value helpers."""
import random

import pytest

from neural_miner.config import CONFIG, UPGRADES
from neural_miner.core import GameState


def test_base_stats():
    s = GameState()
    s.recalculate()
    assert s.hash_power == pytest.approx(1.0)
    assert s.efficiency == pytest.approx(1.0)
    assert s.rare_chance == pytest.approx(CONFIG["base_rare_chance"])
    assert s.auto_mine_rate == 0.0  # no auto_mine upgrade yet


def test_drill_power_scales_hash():
    s = GameState()
    s.upgrades["drill_power"] = 10
    s.recalculate()
    assert s.hash_power == pytest.approx(1 + 10 * 0.10)


def test_quantum_core_doubles_per_level():
    s = GameState()
    s.upgrades["quantum_core"] = 3
    s.recalculate()
    assert s.hash_power == pytest.approx(8.0)  # 2**3


def test_neural_link_prestige_multiplier():
    s = GameState()
    s.prestige_upgrades["neural_link"] = 4
    s.recalculate()
    assert s.hash_power == pytest.approx(1 + 4 * 0.10)


def test_ancient_chip_capped_at_max_stacks():
    cap = CONFIG["artifact_max_stacks"]
    s = GameState()
    s.artifacts["ancient_chip"] = cap + 50  # way over cap
    s.recalculate()
    expected = 1 + cap * CONFIG["artifact_effects"]["ancient_chip"]
    assert s.hash_power == pytest.approx(expected)


def test_efficiency_drill_and_fragments():
    s = GameState()
    s.upgrades["drill_efficiency"] = 10
    s.artifacts["quantum_core_fragment"] = 2
    s.recalculate()
    drill = 1 + 10 * 0.05
    frag = 1 + 2 * CONFIG["artifact_effects"]["quantum_core_fragment"]
    assert s.efficiency == pytest.approx(drill * frag)


def test_rare_chance_scanner_and_cap():
    s = GameState()
    s.upgrades["scanner"] = 5
    s.recalculate()
    expected = CONFIG["base_rare_chance"] + 5 * CONFIG["scanner_rare_bonus"]
    assert s.rare_chance == pytest.approx(expected)
    # Push far past cap
    s.upgrades["scanner"] = 1000
    s.recalculate()
    assert s.rare_chance == pytest.approx(CONFIG["max_rare_chance"])


def test_rare_chance_quantum_entanglement():
    s = GameState()
    s.prestige_upgrades["quantum_entanglement"] = 2
    s.recalculate()
    assert s.rare_chance == pytest.approx(CONFIG["base_rare_chance"] * 1.5)


def test_auto_speed_scales_with_hash():
    s = GameState()
    s.upgrades["auto_mine"] = 4
    s.upgrades["drill_power"] = 10  # hash 2.0
    s.recalculate()
    expected = 4 * CONFIG["auto_base_rate"] * 2.0
    assert s.auto_mine_rate == pytest.approx(expected)


def test_depth_bonus_cooling():
    s = GameState()
    s.upgrades["cooling"] = 5
    assert s.calculate_depth_bonus() == pytest.approx(1 + 5 * CONFIG["cooling_depth_bonus"])


def test_expected_roll_deterministic_whole():
    rng = random.Random(0)
    # Whole number: never rounds up
    assert GameState.expected_roll(5.0, rng) == 5


def test_expected_roll_respects_minimum():
    rng = random.Random(0)
    assert GameState.expected_roll(0.2, rng, minimum=1) >= 1
    assert GameState.expected_roll(0.0, rng, minimum=1) == 1


def test_expected_roll_unbiased_mean():
    rng = random.Random(42)
    n = 20000
    total = sum(GameState.expected_roll(2.3, rng) for _ in range(n))
    assert total / n == pytest.approx(2.3, abs=0.05)


def test_buy_upgrade_success_and_cost_growth():
    s = GameState()
    s.credits = 10**9
    base, mult = UPGRADES["drill_power"]["base_cost"], UPGRADES["drill_power"]["cost_mult"]
    assert s.buy_upgrade("drill_power")
    assert s.upgrades["drill_power"] == 1
    assert s.credits == pytest.approx(10**9 - base)
    assert s.buy_upgrade("drill_power")
    assert s.upgrades["drill_power"] == 2
    assert s.credits == pytest.approx(10**9 - base - int(base * mult))


def test_buy_upgrade_insufficient_credits():
    s = GameState()
    s.credits = 0
    assert not s.buy_upgrade("drill_power")
    assert s.upgrades["drill_power"] == 0


def test_buy_upgrade_max_level():
    s = GameState()
    s.credits = 10**18
    s.upgrades["drill_power"] = UPGRADES["drill_power"]["max_level"]
    assert not s.buy_upgrade("drill_power")


def test_buy_unknown_upgrade():
    s = GameState()
    s.credits = 10**9
    assert not s.buy_upgrade("does_not_exist")


def test_buy_prestige_upgrade():
    s = GameState()
    s.prestige_points = 100
    assert s.buy_prestige_upgrade("neural_link")
    assert s.prestige_upgrades["neural_link"] == 1
    assert s.prestige_points == 100 - CONFIG["prestige_costs"]["neural_link"]


def test_buy_prestige_upgrade_insufficient():
    s = GameState()
    s.prestige_points = 0
    assert not s.buy_prestige_upgrade("time_dilation")
