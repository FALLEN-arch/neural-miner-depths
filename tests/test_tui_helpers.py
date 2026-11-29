# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""TUI helpers: input parsing, color capability, ASCII purity, responsive layout."""
import io

import pytest
from rich.console import Console

import neural_miner.tui.theme as tui
from neural_miner.tui.game import MinerGame
from neural_miner.tui.input import parse_keys
from neural_miner.tui.theme import (
    ASCII_GLYPHS,
    ascii_text,
    color_capability,
    glyph,
)

# ─── key parsing ───

def test_parse_plain_key():
    assert parse_keys(b"q") == ["q"]


def test_parse_arrow_keys():
    assert parse_keys(b"\x1b[A") == ["up"]
    assert parse_keys(b"\x1b[B") == ["down"]
    assert parse_keys(b"\x1b[C") == ["right"]
    assert parse_keys(b"\x1b[D") == ["left"]


def test_parse_backtab():
    assert parse_keys(b"\x1b[Z") == ["backtab"]


def test_parse_tab_and_enter():
    assert parse_keys(b"\t") == ["tab"]
    assert parse_keys(b"\r") == ["enter"]
    assert parse_keys(b"\n") == ["enter"]


def test_parse_lone_escape():
    assert parse_keys(b"\x1b") == ["esc"]


def test_parse_key_repeat():
    assert parse_keys(b"qqq") == ["q", "q", "q"]


def test_parse_unknown_csi_swallowed():
    # An unrecognized CSI sequence should not crash and not emit garbage keys
    keys = parse_keys(b"\x1b[999~")
    assert isinstance(keys, list)


def test_parse_mixed():
    assert parse_keys(b"q\x1b[A") == ["q", "up"]


# ─── color capability ───

def test_color_no_color_disables():
    assert color_capability({"NO_COLOR": "1"}) is None
    assert color_capability({"NO_COLOR": ""}) is None  # empty still disables


def test_color_truecolor():
    assert color_capability({"COLORTERM": "truecolor"}) == "truecolor"
    assert color_capability({"COLORTERM": "24bit"}) == "truecolor"


def test_color_256():
    assert color_capability({"TERM": "xterm-256color"}) == "256"


def test_color_standard():
    assert color_capability({}) == "standard"
    assert color_capability({"TERM": "xterm"}) == "standard"


def test_color_no_color_beats_truecolor():
    assert color_capability({"NO_COLOR": "1", "COLORTERM": "truecolor"}) is None


# ─── ASCII helpers ───

def test_glyph_unicode_mode():
    tui.ASCII_MODE = False
    assert glyph("◆", "*") == "◆"


def test_glyph_ascii_mode():
    tui.ASCII_MODE = True
    assert glyph("◆", "*") == "*"


def test_ascii_text_translates():
    from rich.text import Text
    tui.ASCII_MODE = True
    t = Text("◆ ★ —")
    out = ascii_text(t)
    assert all(ord(c) < 128 for c in out.plain)


def test_ascii_glyphs_table_is_ascii():
    for _, repl in ASCII_GLYPHS.items():
        assert all(ord(c) < 128 for c in repl)


# ─── responsive layout ───

def _make_game(w, h, ascii_mode=False):
    buf = io.StringIO()
    con = Console(file=buf, width=w, height=h, color_system=None)
    g = MinerGame(console=con, ascii_mode=ascii_mode)
    return g, buf


def _render(g, w, h):
    buf = io.StringIO()
    g.console = Console(file=buf, width=w, height=h, color_system=None)
    g._size = (w, h)
    g.console.print(g.make_layout())
    return buf.getvalue()


@pytest.mark.parametrize("w,h", [(39, 20), (40, 11), (20, 5)])
def test_too_small_sizes(w, h):
    g, _ = _make_game(w, h)
    out = _render(g, w, h)
    assert "Terminal too small" in out


@pytest.mark.parametrize("w,h", [(40, 12), (60, 20), (100, 26), (120, 40)])
def test_adequate_sizes_render(w, h):
    g, _ = _make_game(w, h)
    out = _render(g, w, h)
    assert "Terminal too small" not in out


@pytest.mark.parametrize("w,h", [
    (120, 40), (100, 40), (99, 26), (80, 24), (60, 24),
    (59, 30), (50, 18), (40, 12),
])
def test_ascii_mode_purity_all_sizes(w, h):
    g, _ = _make_game(w, h, ascii_mode=True)
    for screen in ("main", "upgrades", "prestige", "achievements", "stats", "settings"):
        g.current_screen = screen
        out = _render(g, w, h)
        bad = {c for c in out if ord(c) > 127}
        assert not bad, f"non-ASCII {bad} at {w}x{h} screen={screen}"


def test_all_screens_render_wide():
    g, _ = _make_game(120, 40)
    for screen in ("main", "upgrades", "prestige", "achievements", "stats", "settings"):
        g.current_screen = screen
        out = _render(g, 120, 40)
        assert out  # produced something


def test_tab_cycles_screens():
    g, _ = _make_game(80, 24)
    order = []
    for _ in range(6):
        g.handle_key("tab")
        order.append(g.current_screen)
    assert order == ["upgrades", "prestige", "achievements", "stats", "settings", "main"]


def test_backtab_reverse():
    g, _ = _make_game(80, 24)
    g.handle_key("tab")
    g.handle_key("backtab")
    assert g.current_screen == "main"


def test_digit_keys_jump():
    g, _ = _make_game(80, 24)
    for digit, screen in tui.SCREENS.items():
        g.handle_key(digit)
        assert g.current_screen == screen


def test_space_mines_on_main():
    g, _ = _make_game(80, 24)
    g.current_screen = "main"
    before = g.state.total_clicks
    g.handle_key(" ")
    assert g.state.total_clicks == before + 1


def test_q_quits():
    g, _ = _make_game(80, 24)
    g.handle_key("q")
    assert not g.running


def test_noninteractive_run_no_save(_isolate_save):
    buf = io.StringIO()
    con = Console(file=buf, width=80, height=24)
    g = MinerGame(console=con)
    g.run()
    out = buf.getvalue()
    assert "Non-interactive mode" in out
    assert not _isolate_save.exists()


def test_apply_theme_high_contrast():
    tui.apply_theme("high-contrast")
    assert tui.P["bg"] == tui.THEME_OVERRIDES["high-contrast"]["bg"]


def test_apply_theme_reset_default():
    tui.apply_theme("high-contrast")
    tui.apply_theme("tokyo-night")
    assert tui.P["bg"] == tui.BASE_PALETTE["bg"]


def test_apply_theme_unknown_keeps_base():
    tui.apply_theme("nonexistent-theme")
    assert tui.P["bg"] == tui.BASE_PALETTE["bg"]
