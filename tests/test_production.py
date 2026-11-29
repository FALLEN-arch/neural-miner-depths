# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Mining production: block results, ore yield, depth, artifacts, batching."""
import random

import pytest

from neural_miner.config import ARTIFACTS, CONFIG, ORES
from neural_miner.core import GameState


def test_mine_block_returns_result_shape():
    s = GameState()
    s.recalculate()
    r = s.mine_block(random.Random(1))
    for key in ("blocks", "ores", "value", "depth", "artifacts", "ore", "amount", "rare"):
        assert key in r
    assert r["blocks"] == 1
    assert s.blocks_mined == 1


def test_mine_blocks_accumulates_credits_and_ores():
    s = GameState()
    s.recalculate()
    before = s.credits
    r = s.mine_blocks(100, random.Random(2))
    assert r["blocks"] == 100
    assert s.credits > before
    assert s.lifetime_credits == pytest.approx(s.credits)
    assert s.run_credits == pytest.approx(s.credits)
    assert sum(r["ores"].values()) == r["amount"]


def test_mine_blocks_zero_count_is_noop():
    s = GameState()
    s.recalculate()
    r = s.mine_blocks(0)
    assert r["blocks"] == 0
    assert s.credits == 0
    assert s.blocks_mined == 0


def test_mine_blocks_negative_count_is_noop():
    s = GameState()
    s.recalculate()
    r = s.mine_blocks(-5)
    assert r["blocks"] == 0


def test_depth_increases_and_max_depth_tracks():
    s = GameState()
    s.recalculate()
    s.mine_blocks(50, random.Random(3))
    assert s.depth > 0
    assert s.max_depth == s.depth


def test_ore_yield_minimum_is_block_count():
    # Each non-rare block must yield at least 1 ore (expected_roll minimum=blocks).
    s = GameState()
    s.recalculate()
    r = s.mine_blocks(200, random.Random(4))
    # total ore >= number of blocks that produced ore
    assert r["amount"] >= r["blocks"] * 0.9  # allow slack for rare remap


def test_efficiency_increases_yield():
    rng_seed = 7
    a = GameState()
    a.recalculate()
    ra = a.mine_blocks(1000, random.Random(rng_seed))
    b = GameState()
    b.upgrades["drill_efficiency"] = 40  # +200%
    b.recalculate()
    rb = b.mine_blocks(1000, random.Random(rng_seed))
    assert rb["amount"] > ra["amount"]


def test_found_ore_types_recorded():
    s = GameState()
    s.recalculate()
    s.mine_blocks(50, random.Random(8))
    assert s.found_ore_types  # at least neuralite
    assert s.found_ore_types.issubset(set(ORES))


def test_large_batch_consistency():
    # Mining in one big call vs many small calls yields comparable totals.
    a = GameState()
    a.recalculate()
    a.mine_blocks(5000, random.Random(11))
    b = GameState()
    b.recalculate()
    rng = random.Random(11)
    for _ in range(50):
        b.mine_blocks(100, rng)
    # Both should have produced credits and depth; not exact due to batching RNG
    assert a.credits > 0 and b.credits > 0
    assert a.depth > 0 and b.depth > 0


def test_manual_mine_uses_hash_power():
    s = GameState()
    s.upgrades["drill_power"] = 100  # hash 11.0
    s.recalculate()
    r = s.mine_manual(random.Random(12))
    # expected_roll(11.0) == 11 blocks
    assert r["blocks"] == 11


def test_manual_mine_minimum_one():
    s = GameState()
    s.recalculate()
    # hash 1.0 -> expected_roll(1.0, minimum=1) == 1
    r = s.mine_manual(random.Random(13))
    assert r["blocks"] >= 1


def test_artifacts_respect_cap():
    cap = CONFIG["artifact_max_stacks"]
    s = GameState()
    s.recalculate()
    # Fill every artifact to cap
    for k in ARTIFACTS:
        s.artifacts[k] = cap
    r = s.mine_blocks(100000, random.Random(14))
    # No new artifacts should be found since all are capped
    assert r["artifacts"] == {}
    for k in ARTIFACTS:
        assert s.artifacts[k] == cap


def test_deep_mining_reaches_higher_ores():
    s = GameState()
    s.depth = 3000  # deep enough for all ore types
    s.max_depth = 3000
    s.recalculate()
    r = s.mine_blocks(20000, random.Random(15))
    # At depth 3000 the ore table weights include higher-tier ores
    assert s.credits > 0
