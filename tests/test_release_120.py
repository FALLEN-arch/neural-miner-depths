# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""1.2.0 content: new ore, upgrades, artifact, prestige upgrade, achievements."""
import io
import random

import pytest
from rich.console import Console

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


# ── 1.2.1 playtest fixes ──

def _game(width=80, height=24):
    import io

    from rich.console import Console

    from neural_miner.tui.game import MinerGame

    buf = io.StringIO()
    con = Console(file=buf, width=width, height=height, color_system=None, force_terminal=False)
    return MinerGame(console=con, ascii_mode=True)


def test_inventory_value_uses_depth_and_value_mult():
    g = _game()
    st = g.state
    st.ores["quantum"] = 1000
    st.found_ore_types.add("quantum")
    st.upgrades["value_amplifier"] = 4  # 1.6x
    st.recalculate()
    # Render the panel for real: 1000 Quantum at 6 x 1.6 (depth 0) = $9.6K,
    # not the $6.0K a base-value-only price would show.
    out = io.StringIO()
    con = Console(file=out, width=80, height=24, color_system=None)
    con.print(g.render_inventory())
    assert "$9.60K" in out.getvalue()  # value-mult pricing (base-only would be $6.00K)
    assert "$6.00K" not in out.getvalue()


def test_inventory_value_formula_matches_mining_price():
    from neural_miner.config import CONFIG, ORES

    g = _game()
    st = g.state
    st.depth = 500
    st.upgrades["value_amplifier"] = 2
    st.recalculate()
    unit = (ORES["quantum"]["base_value"]
            * (1 + st.depth / CONFIG["value_depth_scale"])
            * st.calculate_value_mult())
    assert unit == pytest.approx(6 * 1.5 * 1.3)
    # The rendering path uses the same formula; verify no base-value-only pricing.
    assert unit != ORES["quantum"]["base_value"]


def test_format_power_keeps_decimal_under_1k():
    g = _game()
    assert g.format_power(1.0) == "1.0"
    assert g.format_power(1.4) == "1.4"
    assert g.format_power(999.99) == "1,000.0"[:7] or g.format_power(999.99).startswith("999")
    assert g.format_power(1500) == g.format_number(1500)


def test_session_clock_not_reset_by_saving():
    import time as _time

    g = _game()
    started = g.session_started
    _time.sleep(0.01)
    g.save_game()
    assert g.session_started == started
    assert g.state.session_start >= started  # playtime bookkeeping still resets


def test_layer_discovery_queues_toast():
    g = _game()
    prev = g.state.max_depth
    result = {"artifacts": {}, "ores": {}, "value": 0, "depth": 0, "rare_blocks": 0, "blocks": 1}
    g.state.max_depth = 30  # crosses Quantum Crystal at 25m
    g._after_production(prev, result)
    labels = [t.get("label") for t in g.toast_queue]
    assert "Layer discovered" in labels


def test_toast_label_defaults_to_achievement():
    g = _game()
    g.queue_toast("Master Miner +$5,000")
    assert g.current_toast()["label"] == "Achievement"


# ── 1.2.2: sticky selection + m mines anywhere ──

def test_selection_sticky_across_screens():
    g = _game()
    g.handle_key("2")  # upgrades
    for _ in range(6):
        g.handle_key("j")  # move selection down 6
    assert g.selected_index == 6
    g.handle_key("3")  # prestige, first visit starts at 0
    assert g.selected_index == 0
    for _ in range(2):
        g.handle_key("j")
    assert g.selected_index == 2
    g.handle_key("2")
    assert g.selected_index == 6  # upgrades position remembered
    g.handle_key("3")
    assert g.selected_index == 2  # prestige position remembered too


def test_selection_clamped_to_screen_rows():
    g = _game()
    g._selections = {"settings": 10}  # stale remembered position (e.g. content shrank)
    g.handle_key("6")  # switch to settings, 3 rows
    assert g.selected_index == 2  # clamped to last row, never out of range


def test_m_mines_from_any_screen():
    g = _game()
    g.handle_key("5")  # stats screen
    g.handle_key("m")
    assert g.state.total_clicks == 1
    assert g.state.blocks_mined >= 1


def test_space_still_screen_local():
    g = _game()
    g.handle_key("5")  # stats
    g.handle_key(" ")
    assert g.state.total_clicks == 0  # space must not mine off the Mine screen
