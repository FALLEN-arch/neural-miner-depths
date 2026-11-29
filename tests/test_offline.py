# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Auto-mining and offline accumulation."""
import random

import pytest

from neural_miner.config import CONFIG
from neural_miner.core import GameState


def _auto_state(level=4):
    s = GameState()
    s.upgrades["auto_mine"] = level
    s.recalculate()
    return s


def test_no_auto_rate_no_progress():
    s = GameState()
    s.recalculate()
    r = s.advance_auto(100, rng=random.Random(1))
    assert r["blocks"] == 0
    assert s.auto_block_remainder == 0


def test_advance_auto_produces_blocks():
    s = _auto_state(level=4)  # rate = 4 * 0.5 * 1.0 = 2.0
    r = s.advance_auto(10, rng=random.Random(2))
    assert r["blocks"] == 20
    assert r["seconds"] == 10


def test_advance_auto_zero_seconds():
    s = _auto_state()
    r = s.advance_auto(0, rng=random.Random(3))
    assert r["blocks"] == 0


def test_advance_auto_negative_seconds_clamped():
    s = _auto_state()
    r = s.advance_auto(-5, rng=random.Random(4))
    assert r["blocks"] == 0


def test_remainder_carries_between_ticks():
    s = _auto_state(level=1)  # rate 0.5
    r1 = s.advance_auto(1, rng=random.Random(5))  # 0.5 blocks -> 0, rem 0.5
    assert r1["blocks"] == 0
    assert s.auto_block_remainder == pytest.approx(0.5)
    r2 = s.advance_auto(1, rng=random.Random(6))  # 0.5 + 0.5 = 1 block
    assert r2["blocks"] == 1
    assert s.auto_block_remainder == pytest.approx(0.0)


def test_offline_sets_progress_seconds():
    s = _auto_state(level=4)
    s.advance_auto(100, offline=True, rng=random.Random(7))
    assert s.offline_progress == 100


def test_offline_dilation_prestige_doubles():
    a = _auto_state(level=4)
    a.prestige_upgrades["time_dilation"] = 1
    a.recalculate()
    ra = a.advance_auto(100, offline=True, rng=random.Random(8))

    b = _auto_state(level=4)
    rb = b.advance_auto(100, offline=True, rng=random.Random(8))
    # dilated should produce ~2x blocks
    assert ra["blocks"] == pytest.approx(rb["blocks"] * CONFIG["offline_dilation_mult"], rel=0.05)


def test_offline_temporal_gear_bonus():
    s = _auto_state(level=4)
    s.artifacts["temporal_gear"] = 5  # +50%
    s.recalculate()
    r = s.advance_auto(100, offline=True, rng=random.Random(9))
    base_rate = 4 * CONFIG["auto_base_rate"]
    expected = int(100 * base_rate * 1.5)
    assert r["blocks"] == pytest.approx(expected, rel=0.05)


def test_online_ignores_offline_multipliers():
    s = _auto_state(level=4)
    s.artifacts["temporal_gear"] = 5
    s.prestige_upgrades["time_dilation"] = 1
    s.recalculate()
    r = s.advance_auto(100, offline=False, rng=random.Random(10))
    base_rate = 4 * CONFIG["auto_base_rate"]
    assert r["blocks"] == pytest.approx(int(100 * base_rate), rel=0.02)
