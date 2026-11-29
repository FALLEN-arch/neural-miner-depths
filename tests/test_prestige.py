# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Prestige: gating, point gain, reset semantics."""
import pytest

from neural_miner.config import ARTIFACTS, CONFIG, ORES, UPGRADES
from neural_miner.core import GameState


def test_cannot_prestige_below_depth():
    s = GameState()
    s.max_depth = CONFIG["prestige_depth"] - 1
    assert not s.can_prestige()


def test_can_prestige_at_depth():
    s = GameState()
    s.max_depth = CONFIG["prestige_depth"]
    assert s.can_prestige()


def test_prestige_gain_depth_points():
    s = GameState()
    s.max_depth = 2500
    s.run_credits = 0
    expected = max(1, int(2500 / CONFIG["prestige_depth_pp"]))
    assert s.prestige_gain() == expected


def test_prestige_gain_credit_points_capped():
    s = GameState()
    s.max_depth = 1000
    s.run_credits = 10**12  # enormous
    depth_pts = int(1000 / CONFIG["prestige_depth_pp"])
    assert s.prestige_gain() == depth_pts + CONFIG["prestige_credit_cap"]


def test_prestige_gain_minimum_one():
    s = GameState()
    s.max_depth = CONFIG["prestige_depth"]  # exactly at gate
    s.run_credits = 0
    assert s.prestige_gain() >= 1


def test_do_prestige_resets_run_state():
    s = GameState()
    s.max_depth = 5000
    s.depth = 5000
    s.run_credits = 50_000_000
    s.credits = 1_000_000
    for uid in UPGRADES:
        s.upgrades[uid] = 3
    for oid in ORES:
        s.ores[oid] = 100
    for aid in ARTIFACTS:
        s.artifacts[aid] = 2
    s.recalculate()

    gained = s.do_prestige()

    assert s.prestige_level == 1
    assert s.total_prestiges == 1
    assert s.prestige_points == gained
    assert s.credits == 0
    assert s.run_credits == 0
    assert s.depth == 0
    assert s.max_depth == 0
    assert all(v == 0 for v in s.upgrades.values())
    assert all(v == 0 for v in s.ores.values())
    assert all(v == 0 for v in s.artifacts.values())
    assert s.hash_power == pytest.approx(1.0)


def test_do_prestige_keeps_prestige_upgrades():
    s = GameState()
    s.max_depth = 1000
    s.prestige_upgrades["neural_link"] = 2
    s.do_prestige()
    assert s.prestige_upgrades["neural_link"] == 2


def test_do_prestige_void_walker_start_depth():
    s = GameState()
    s.max_depth = 1000
    s.prestige_upgrades["void_walker"] = 3
    s.do_prestige()
    assert s.depth == 300
    assert s.max_depth == 300


def test_prestige_accumulates_points():
    s = GameState()
    s.max_depth = 1000
    g1 = s.do_prestige()
    s.max_depth = 2000
    s.run_credits = 0
    g2 = s.do_prestige()
    assert s.prestige_points == g1 + g2
    assert s.total_prestiges == 2
