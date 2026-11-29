# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Achievement unlocking and reward grants."""
import pytest

from neural_miner.config import ACHIEVEMENTS, CONFIG, ORES, UPGRADES
from neural_miner.core import GameState


def test_first_ore_achievement():
    s = GameState()
    s.blocks_mined = 1
    newly = s.check_achievements()
    assert "first_ore" in newly
    assert s.achievements["first_ore"]
    assert s.credits == ACHIEVEMENTS["first_ore"]["reward"]


def test_depth_achievements():
    s = GameState()
    s.max_depth = 150
    newly = s.check_achievements()
    assert "depth_100" in newly
    assert "depth_1000" not in newly


def test_depth_1000_achievement():
    s = GameState()
    s.max_depth = CONFIG["prestige_depth"]
    newly = s.check_achievements()
    assert "depth_1000" in newly


def test_millionaire():
    s = GameState()
    s.lifetime_credits = 1_000_000
    newly = s.check_achievements()
    assert "millionaire" in newly


def test_first_prestige():
    s = GameState()
    s.total_prestiges = 1
    newly = s.check_achievements()
    assert "first_prestige" in newly


def test_all_ores():
    s = GameState()
    s.found_ore_types = set(ORES)
    newly = s.check_achievements()
    assert "all_ores" in newly


def test_max_drill():
    s = GameState()
    s.upgrades["drill_power"] = UPGRADES["drill_power"]["max_level"]
    newly = s.check_achievements()
    assert "max_drill" in newly


def test_achievement_only_unlocks_once():
    s = GameState()
    s.blocks_mined = 1
    s.check_achievements()
    credits_after_first = s.credits
    newly = s.check_achievements()
    assert "first_ore" not in newly
    assert s.credits == credits_after_first  # no double reward


def test_multiple_rewards_sum():
    s = GameState()
    s.blocks_mined = 1
    s.max_depth = 150
    s.lifetime_credits = 2_000_000
    newly = s.check_achievements()
    expected = sum(ACHIEVEMENTS[a]["reward"] for a in newly)
    assert s.credits == expected
    assert "first_ore" in newly and "depth_100" in newly and "millionaire" in newly
