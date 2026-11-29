# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Palette, ASCII fallback, color detection, and Rich draw primitives."""

import os
from typing import Optional

from rich import box
from rich.console import Console, Group
from rich.panel import Panel
from rich.style import Style
from rich.table import Table
from rich.text import Text

# ─── Constants & Data ───
ASCII = {
    "logo": r"""
    ███╗   ███╗ █████╗ ██████╗ ███████╗██████╗     ██████╗ ██████╗ ███████╗
    ████╗ ████║██╔══██╗██╔══██╗██╔════╝██╔══██╗    ██╔══██╗██╔══██╗██╔════╝
    ██╔████╔██║███████║██████╔╝█████╗  ██████╔╝    ██████╔╝██████╔╝█████╗
    ██║╚██╔╝██║██╔══██║██╔══██╗██══╝  ██╔══██╗    ██╔═══╝ ██╔═══╝ ██╔══╝
    ██║ ╚═╝ ██║██║  ██║██║  ██║███████╗██║  ██║    ██║     ██║     ███████╗
    ╚═╝     ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝    ╚═╝     ╚═╝     ╚══════╝
    """,
    "mine": r"""
          ╭─────────────────────╮
         ╱  ░░░░░░░░░░░░░░░░░  ╲
        │  ░  DEPTH: {depth}  ░  │
        │  ░░░░░░░░░░░░░░░░░░░  │
        │  ░  ████████████  ░  │
        │  ░  █  ORE  █  ░  ░  │
        │  ░  ████████████  ░  │
        │  ░  ████████████  ░  │
        │  ░░░░░░░░░░░░░░░░░░░  │
         ╲_____________________╱
    """,
    "drill": r"""
         ◈
        ╱╲
       ◈──◈
      ╱╲ ╲╱
     ◈──◈──◈
    ╱╲ ╲╱ ╲╱
   ◈──◈──◈──◈
  ╱╲ ╲╱ ╲╱ ╲╱
 ◈──◈──◈──◈──◈
    ▼ ▼ ▼ ▼ ▼
    """,
    "artifact": r"""
      ╭─────╮
     ╱  ✦  ╲
    │  ◈ ◈  │
     ╲  ✦  ╱
      ╰─────╯
    """,
}


# ─── Theme & UI helpers ───
# Tokyo-Night style palette. Change these and the whole UI re-themes.
P = {
    "bg": "#1a1b26", "sel": "#2f3549", "dim": "#565f89", "text": "#c0caf5",
    "cyan": "#7dcfff", "blue": "#7aa2f7", "purple": "#bb9af7", "green": "#9ece6a",
    "yellow": "#e0af68", "red": "#f7768e", "orange": "#ff9e64", "rock": "#16161e",
}


BASE_PALETTE = P.copy()
THEME_OVERRIDES = {
    "tokyo-night": {},
    "high-contrast": {
        "bg": "#000000", "sel": "#303030", "dim": "#a0a0a0", "text": "#ffffff",
        "cyan": "#00ffff", "blue": "#5fafff", "purple": "#ff87ff",
        "green": "#00ff00", "yellow": "#ffff00", "red": "#ff5f5f",
        "orange": "#ffaf00", "rock": "#080808",
    },
}
THEME_LABELS = {"tokyo-night": "Tokyo Night", "high-contrast": "High Contrast"}
AUTOSAVE_INTERVALS = (0, 10, 30, 60, 300)
SCREENS = {
    "1": "main", "2": "upgrades", "3": "prestige",
    "4": "achievements", "5": "stats", "6": "settings",
}
SCREEN_LABELS = {
    "main": "Mine", "upgrades": "Upgrades", "prestige": "Prestige",
    "achievements": "Achievements", "stats": "Stats", "settings": "Settings",
}


def apply_theme(theme: str) -> None:
    """Extend the original palette without replacing its default appearance."""
    P.update(BASE_PALETTE)
    P.update(THEME_OVERRIDES.get(theme, {}))


ASCII_OVERRIDE = os.environ.get("NEURAL_MINER_ASCII", "").lower() in ("1", "true", "yes", "on")
ASCII_MODE = ASCII_OVERRIDE
ASCII_GLYPHS = str.maketrans({
    "█": "#", "▀": "=", "░": ":", "◆": "*", "◇": ".", "◈": "*",
    "·": ".", "┈": "-", "│": "|", "┃": "|", "▐": "[", "▌": "]",
    "╲": "\\", "╱": "/", "▼": "v", "◂": "<", "▸": ">", "✦": "*",
    "★": "*", "✓": "+", "○": "o", "↑": "^", "↓": "v", "…": "~", "—": "-",
    "←": "<", "→": ">", "⛏": "M",
})


def glyph(normal: str, fallback: str) -> str:
    return fallback if ASCII_MODE else normal


def ascii_text(text: Text) -> Text:
    if ASCII_MODE:
        text.plain = text.plain.translate(ASCII_GLYPHS)
    return text


def color_capability(environ=None) -> Optional[str]:
    """Honor NO_COLOR, then avoid truecolor unless the terminal advertises it."""
    environ = os.environ if environ is None else environ
    if "NO_COLOR" in environ:
        return None
    if environ.get("COLORTERM", "").lower() in ("truecolor", "24bit"):
        return "truecolor"
    return "256" if "256color" in environ.get("TERM", "") else "standard"


def make_console() -> Console:
    return Console(color_system=color_capability(), no_color="NO_COLOR" in os.environ, highlight=False)


def _rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a: str, b: str, t: float) -> str:
    """Blend hex color a -> b by t (0..1)."""
    t = max(0.0, min(1.0, t))
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(_rgb(a), _rgb(b)))


def gradient(s: str, c1: str, c2: str, bold: bool = False) -> Text:
    t = Text(no_wrap=True)
    n = max(1, len(s) - 1)
    for i, ch in enumerate(s):
        t.append(ch, Style(color=mix(c1, c2, i / n), bold=bold))
    return t


PARTIAL = " ▏▎▍▌▋▊▉"
SPARK = "▁▂▃▄▅▆▇█"


def bar(frac: float, width: int, c1: Optional[str] = None, c2: Optional[str] = None, track: Optional[str] = None) -> Text:
    """Smooth gradient progress bar with 1/8-cell precision."""
    c1, c2, track = c1 or P["cyan"], c2 or P["purple"], track or P["sel"]
    frac = max(0.0, min(1.0, frac))
    width = max(1, width)
    total = frac * width
    full = int(total)
    part = int((total - full) * 8)
    t = Text(no_wrap=True)
    if ASCII_MODE:
        t.append("#" * full, c1)
        t.append("-" * (width - full), track)
        return t
    for i in range(full):
        t.append("█", Style(color=mix(c1, c2, i / max(1, width - 1))))
    used = full
    if full < width and part:
        t.append(PARTIAL[part], Style(color=mix(c1, c2, full / max(1, width - 1)), bgcolor=track))
        used += 1
    if width - used > 0:
        t.append("█" * (width - used), Style(color=track))
    return t


def sparkline(values, width: int) -> Text:
    vals = list(values)[-width:]
    vals = [0.0] * (width - len(vals)) + vals
    hi = max(vals) or 1.0
    t = Text(no_wrap=True)
    if ASCII_MODE:
        levels = "_.:-=+*#"
        for value in vals:
            t.append(levels[0 if value <= 0 else max(1, int(value / hi * 7))], P["sel"] if value <= 0 else P["cyan"])
        return t
    for v in vals:
        if v <= 0:
            t.append("▁", P["sel"])
        else:
            idx = max(1, int(v / hi * 7))
            t.append(SPARK[idx], mix(P["blue"], P["cyan"], v / hi))
    return t


class Dyn:
    """Renderable that receives its real (width, height), so content can fill its panel."""

    def __init__(self, fn):
        self.fn = fn

    def __rich_console__(self, console, options):
        w = options.max_width
        h = options.height or console.size.height
        for line in self.fn(w, h):
            yield ascii_text(line) if isinstance(line, Text) else line


def crop_tables(renderable):
    if isinstance(renderable, Table):
        if ASCII_MODE:
            for column in renderable.columns:
                column.overflow = "crop"
    elif isinstance(renderable, Group):
        for child in renderable.renderables:
            crop_tables(child)
    return renderable


def card(body, title=None, color: Optional[str] = None, subtitle=None) -> Panel:
    """btop-style rounded panel: title on the top-left border, dimmed border."""
    color = color or P["dim"]
    body = crop_tables(body)
    return Panel(
        body,
        title=ascii_text(Text(f" {title} ", style=f"bold {color}")) if title else None,
        title_align="left",
        subtitle=ascii_text(Text(f" {subtitle} ", style=P["dim"])) if subtitle else None,
        subtitle_align="right",
        border_style=mix(color, P["bg"], 0.55),
        box=box.ASCII if ASCII_MODE else box.ROUNDED,
        padding=(0, 1),
    )


def kv_table(rows) -> Table:
    t = Table.grid(padding=(0, 2))
    t.add_column(style=P["dim"], no_wrap=True)
    t.add_column(justify="right", style=P["text"], no_wrap=True)
    for k, v in rows:
        t.add_row(k, v)
    return crop_tables(t)
