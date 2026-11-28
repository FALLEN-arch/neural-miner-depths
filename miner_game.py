#!/usr/bin/env python3
"""
⛏️  NEURAL MINER: DEPTHS — A Mining Idle Game
Beautiful TUI game with progression, upgrades, prestige, achievements
Pure single-player — no network, no crypto, just fun
"""

import argparse
import atexit
import os
import queue
import random
import select
import signal
import sys
import termios
import threading
import time
import tty
from collections import deque
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from rich import box
from rich.align import Align
from rich.console import Console, Group
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.style import Style
from rich.table import Table
from rich.text import Text

from neural_miner.core import (
    ACHIEVEMENTS, ARTIFACTS, CONFIG, ORES, PRESTIGE_UPGRADES, SAVE_PATH,
    UPGRADES, VERSION, GameState, load_state, save_state,
)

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


ASCII_MODE = os.environ.get("NEURAL_MINER_ASCII", "").lower() in ("1", "true", "yes", "on")
ASCII_GLYPHS = str.maketrans({
    "█": "#", "▀": "=", "░": ":", "◆": "*", "◇": ".", "◈": "*",
    "·": ".", "┈": "-", "│": "|", "┃": "|", "▐": "[", "▌": "]",
    "╲": "\\", "╱": "/", "▼": "v", "◂": "<", "▸": ">", "✦": "*",
    "★": "*", "✓": "+", "○": "o", "↑": "^", "↓": "v", "…": "~", "—": "-",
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


def bar(frac: float, width: int, c1: str = P["cyan"], c2: str = P["purple"], track: str = P["sel"]) -> Text:
    """Smooth gradient progress bar with 1/8-cell precision."""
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


def card(body, title=None, color: str = P["dim"], subtitle=None) -> Panel:
    """btop-style rounded panel: title on the top-left border, dimmed border."""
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


# ─── Keyboard parsing ───
KEYMAP = {
    b"\x1b[A": "up", b"\x1b[B": "down", b"\x1b[C": "right", b"\x1b[D": "left",
    b"\x1bOA": "up", b"\x1bOB": "down", b"\x1bOC": "right", b"\x1bOD": "left",
    b"\x1b[Z": "backtab",
}


def parse_keys(data: bytes) -> List[str]:
    """Turn a raw byte chunk into key names. Handles key repeat (many keys per read) and lone Esc."""
    keys, i = [], 0
    while i < len(data):
        b = data[i:i + 1]
        if b == b"\x1b":
            seq = data[i:i + 3]
            if seq in KEYMAP:
                keys.append(KEYMAP[seq])
                i += 3
            elif data[i + 1:i + 2] == b"[":  # unknown CSI sequence: swallow it
                j = i + 2
                while j < len(data) and not (0x40 <= data[j] <= 0x7E):
                    j += 1
                i = j + 1
            else:
                keys.append("esc")
                i += 1
            continue
        if b == b"\t":
            keys.append("tab")
        elif b in (b"\r", b"\n"):
            keys.append("enter")
        else:
            ch = b.decode("utf-8", "ignore")
            if ch:
                keys.append(ch)
        i += 1
    return keys


# ─── Game Engine ───
class MinerGame:
    def __init__(self, console: Optional[Console] = None, ascii_mode: Optional[bool] = None):
        global ASCII_MODE
        if ascii_mode is not None:
            ASCII_MODE = ascii_mode
        self.console = console if console is not None else make_console()
        self._size = self.console.size
        self.state = GameState()
        self.running = True
        self.current_screen = "main"  # main, upgrades, prestige, achievements, settings
        self.selected_index = 0
        self.messages: List[str] = []
        self.particles: List[Dict] = []
        self.tick_timer = 0
        self._auto_blocks = 0
        self._auto_value = 0.0
        self._auto_depth = 0.0
        self.income_hist = deque(maxlen=120)
        self._inc_t = time.time()
        self._inc_last = None
        self._last_mine = 0.0
        self._geom = (40, 10)
        self._resized = False
        self.offline_summary = None
        self._terminal_fd: Optional[int] = None
        self._old_term = None
        self._previous_winch = None

        # Load save
        self.load_game()

        # Apply offline progress
        self.apply_offline_progress()

        # Recalculate derived stats
        self.recalculate()

    def _handle_resize(self, signum=None, frame=None):
        self._resized = True

    def _install_resize_handler(self):
        if threading.current_thread() is threading.main_thread() and hasattr(signal, "SIGWINCH"):
            try:
                self._previous_winch = signal.signal(signal.SIGWINCH, self._handle_resize)
            except (OSError, ValueError):
                self._previous_winch = None

    def _restore_resize_handler(self):
        previous = getattr(self, "_previous_winch", None)
        if previous is not None and hasattr(signal, "SIGWINCH"):
            try:
                signal.signal(signal.SIGWINCH, previous)
            except (OSError, ValueError):
                pass
        self._previous_winch = None

    def _restore_terminal(self):
        """Idempotent crash/exit hook; safe to call from finally and atexit."""
        self.running = False
        self._restore_resize_handler()
        if self._terminal_fd is not None and self._old_term is not None:
            try:
                termios.tcsetattr(self._terminal_fd, termios.TCSADRAIN, self._old_term)
            except (OSError, termios.error):
                pass
            self._terminal_fd = None
            self._old_term = None

    def recalculate(self):
        self.state.recalculate()

    def apply_offline_progress(self):
        now = time.time()
        elapsed = max(0.0, now - self.state.last_save)
        if elapsed >= CONFIG["offline_min_seconds"] and self.state.auto_mine_rate > 0:
            seconds = min(elapsed, CONFIG["offline_cap_hours"] * 3600)
            prev_max = self.state.max_depth
            self.offline_summary = self.state.advance_auto(seconds, offline=True)
            self.offline_summary["elapsed"] = elapsed
            self._after_production(prev_max, self.offline_summary)
            self.add_message(
                f"[green]Welcome back! {self.offline_summary['blocks']:,} real blocks mined, "
                f"+${self.offline_summary['value']:,.0f}, +{self.offline_summary['depth']:,.1f}m[/]"
            )
        self.state.last_save = now

    def add_message(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.messages.append(f"[dim]{ts}[/] {msg}")
        if len(self.messages) > 50:
            self.messages = self.messages[-50:]

    def save_game(self):
        self.state.playtime += time.time() - self.state.session_start
        self.state.session_start = time.time()
        try:
            save_state(self.state, SAVE_PATH)
        except Exception as e:
            self.add_message(f"[red]Save failed: {e}[/]")

    def load_game(self):
        self.state, status = load_state(SAVE_PATH)
        if status == "loaded":
            self.state.session_start = time.time()
            self.add_message("[green]Game loaded successfully[/]")
        elif status == "new":
            self.add_message("[cyan]New game started! Press [bold]space[/] to mine[/]")
        else:
            self.add_message(f"[red]{status}; starting fresh[/]")

    def spawn_particle(self, x: int, y: int, char: str = "✦", color: str = "#00ffff"):
        self.particles.append({
            "x": x + random.uniform(-2, 2),
            "y": y,
            "vx": random.uniform(-0.3, 0.3),
            "vy": random.uniform(-0.5, -0.1),
            "char": char,
            "color": color,
            "life": 1.0,
        })

    def update_particles(self):
        for p in self.particles[:]:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vy"] += 0.02
            p["life"] -= 0.02
            if p["life"] <= 0:
                self.particles.remove(p)

    # ─── Screens ───
    def _layer_at(self, d: int) -> str:
        best = "neuralite"
        for k, v in ORES.items():
            if v["depth"] <= d:
                best = k
        return best

    def _sample_income(self):
        now = time.time()
        if self._inc_last is None:
            self._inc_last, self._inc_t = self.state.lifetime_credits, now
            return
        if now - self._inc_t >= 1.0:
            gained = max(0.0, self.state.lifetime_credits - self._inc_last)
            self.income_hist.append(gained / (now - self._inc_t))
            self._inc_last, self._inc_t = self.state.lifetime_credits, now

    def _income_now(self) -> float:
        recent = list(self.income_hist)[-3:]
        return sum(recent) / len(recent) if recent else 0.0

    def render_header(self, compact: bool = False):
        st = self.state
        left = gradient("NM" if compact else "NEURAL MINER", P["cyan"], P["purple"], bold=True)
        if not compact:
            left.append("  DEPTHS", P["dim"])
        if st.prestige_level > 0:
            left.append(f"  P{st.prestige_level}", Style(color=P["bg"], bgcolor=P["purple"], bold=True))

        right = Text(no_wrap=True)

        def item(label, val, color):
            right.append(f"{label} ", P["dim"])
            right.append(val, f"bold {color}")
            right.append("  " if compact else "   ")

        item("$", self.format_number(st.credits), P["green"])
        if st.prestige_points > 0 and not compact:
            item("pp", str(st.prestige_points), P["purple"])
        item("depth ", f"{st.depth:,.0f}m", P["cyan"])
        if not compact:
            item("pow", f"{self.format_number(st.hash_power)} H/s", P["yellow"])
            item("eff", f"{st.efficiency:.2f}x", P["orange"])
        right.rstrip()

        g = Table.grid(expand=True)
        g.add_column(ratio=1, no_wrap=True)
        g.add_column(justify="right", no_wrap=True)
        g.add_row(left, right)
        crop_tables(g)
        if compact:
            return g
        return Panel(g, box=box.ASCII if ASCII_MODE else box.ROUNDED, border_style=mix(P["cyan"], P["bg"], 0.55), padding=(0, 1))

    def render_footer(self, compact: bool = False):
        tabs = [("1", "Mine", "main"), ("2", "Upgrades", "upgrades"), ("3", "Prestige", "prestige"),
                ("4", "Achievements", "achievements"), ("5", "Stats", "stats")]
        if compact:
            labels = {"main": "Mine", "upgrades": "Up", "prestige": "Prest", "achievements": "Ach", "stats": "Stats"}
            text = Text(no_wrap=True, overflow="crop" if ASCII_MODE else "ellipsis")
            for i, (k, name, scr) in enumerate(tabs):
                if i:
                    text.append(glyph(" · ", " | "), P["dim"])
                style = Style(color=P["bg"], bgcolor=P["cyan"], bold=True) if scr == self.current_screen else P["dim"]
                text.append(f"{k} {labels[scr]}", style)
            return Group(text, Text({
                "main": "Enter mine | s save | q quit",
                "upgrades": "b buy | s save | q quit",
                "prestige": "b buy | p prestige | s save | q quit",
            }.get(self.current_screen, "1-5 panels | s save | q quit"), style=P["dim"], no_wrap=True, overflow="crop" if ASCII_MODE else "ellipsis"))
        left = Text(no_wrap=True)
        left.append(" ")
        for k, name, scr in tabs:
            if scr == self.current_screen:
                left.append(f" {k} {name} ", Style(color=P["bg"], bgcolor=P["cyan"], bold=True))
            else:
                left.append(f" {k} ", P["cyan"])
                left.append(f"{name} ", P["dim"])
            left.append(" ")
        hint = {
            "main": "enter/space mine · tab next",
            "upgrades": "j/k select · enter/b buy",
            "prestige": "j/k select · enter/b buy · p prestige",
        }.get(self.current_screen, "")
        separator = glyph("  ·  ", "  |  ")
        right = ascii_text(Text(f"{hint}{separator if hint else ''}s save · q quit ", style=P["dim"], no_wrap=True))
        g = Table.grid(expand=True)
        g.add_column(ratio=1, no_wrap=True)
        g.add_column(justify="right", no_wrap=True)
        g.add_row(left, right)
        crop_tables(g)
        return g

    # ── Main screen ──
    def render_mine_view(self):
        return card(Dyn(self._draw_shaft), "Shaft", P["green"], subtitle="enter/space = mine")

    def _draw_shaft(self, w: int, h: int):
        st = self.state
        M = 5  # meters per row
        yd = max(3, h // 3)  # row the drill sits on
        gut = 8 if w >= 40 else 0
        shaft_w = 9 if w - gut >= 30 else 5
        half = shaft_w // 2
        cx = gut + (w - gut) // 2
        self._geom = (cx, yd)
        now = time.time()
        mining = (now - self._last_mine) < 0.25
        cells = [[(" ", None)] * w for _ in range(h)]

        def put(r, c, ch, sty):
            if 0 <= r < h and 0 <= c < w:
                cells[r][c] = (ch, sty)

        for r in range(h):
            d = int(st.depth) + (r - yd) * M
            row = cells[r]
            if d < 0:  # sky
                idx = d // M
                for c in range(gut, w):
                    if (idx * 7919 + c * 104729) % 53 == 0:
                        row[c] = ("·", P["dim"])
                continue
            idx = d // M
            layer = self._layer_at(d)
            base = ORES[layer]["color"]
            if d < M:  # surface
                for c in range(gut, w):
                    row[c] = ("▀", P["green"])
            elif layer != self._layer_at(d - M):  # layer boundary
                for c in range(gut, w):
                    row[c] = ("┈", mix(base, P["bg"], 0.35))
                for k, ch in enumerate(f" {ORES[layer]['name']} "):
                    if gut + 2 + k < w:
                        row[gut + 2 + k] = (ch, f"bold {base}")
            else:  # rock with ore flecks
                for c in range(gut, w):
                    v = ((idx * 73856093) ^ (c * 19349663)) % 100
                    if v < 4:
                        row[c] = ("◆", mix(base, P["bg"], 0.2))
                    elif v < 14:
                        row[c] = ("·", mix(base, P["bg"], 0.55))
                    elif v < 70:
                        row[c] = ("░", mix(base, P["bg"], 0.85))
            if gut:
                row[gut - 1] = ("│", P["dim"])
                if (r - yd) % 4 == 0:
                    for k, ch in enumerate(f"{d:>6,}m"):
                        row[k] = (ch, P["dim"])

        # open shaft above the drill + rope
        if cx - half >= gut and cx + half < w:
            for r in range(0, min(yd + 1, h)):
                d = int(st.depth) + (r - yd) * M
                if d >= M:
                    for c in range(cx - half, cx + half + 1):
                        cells[r][c] = (" ", None)
                    cells[r][cx - half] = ("┃", P["dim"])
                    cells[r][cx + half] = ("┃", P["dim"])
                if r < yd:
                    cells[r][cx] = ("│", mix(P["dim"], P["text"], 0.35))

        # drill
        body = P["yellow"] if mining else P["cyan"]
        spin = int(now * (16 if mining else 6)) % 2
        for k, ch in enumerate("▐███▌"):
            put(yd - 1, cx - 2 + k, ch, body)
        for k, ch in enumerate(" ╲▼╱ " if spin else " ╱▼╲ "):
            put(yd, cx - 2 + k, ch, body)
        put(yd + 1, cx, "▼", mix(body, P["bg"], 0.4))
        for k, ch in enumerate(f" ◂ {st.depth:,.0f}m"):
            put(yd, cx + half + 2 + k, ch, f"bold {P['text']}")

        # particles
        for p in self.particles:
            put(int(p["y"]), int(p["x"]), p["char"], mix(P["bg"], p["color"], p["life"]))

        lines = []
        for row in cells:
            t = Text(no_wrap=True, overflow="crop")
            run, cur = "", None
            for ch, sty in row:
                if sty != cur:
                    if run:
                        t.append(run.translate(ASCII_GLYPHS) if ASCII_MODE else run, cur)
                    run, cur = ch, sty
                else:
                    run += ch
            if run:
                t.append(run.translate(ASCII_GLYPHS) if ASCII_MODE else run, cur)
            lines.append(t)
        return lines[:h]

    def render_telemetry(self):
        def draw(w, h):
            st = self.state
            out = []
            head = Text(no_wrap=True)
            head.append("income ", P["dim"])
            head.append(f"${self.format_number(self._income_now())}/s", f"bold {P['green']}")
            head.append("   lifetime ", P["dim"])
            head.append(f"${self.format_number(st.lifetime_credits)}", P["text"])
            out += [head, sparkline(self.income_hist, w)]

            nxt = next((v for v in ORES.values() if v["depth"] > st.depth), None)
            if nxt:
                prev = max((v["depth"] for v in ORES.values() if v["depth"] <= st.depth), default=0)
                frac = (st.depth - prev) / max(1, nxt["depth"] - prev)
                lab = Text(no_wrap=True)
                lab.append("next layer ", P["dim"])
                lab.append(nxt["name"], nxt["color"])
                lab.append(f"  {nxt['depth'] - st.depth:,.0f}m", P["dim"])
                out += [lab, bar(frac, w, P["cyan"], nxt["color"])]
            else:
                out += [Text("deepest layer reached", P["purple"]), bar(1.0, w, P["blue"], P["purple"])]

            lab = Text(no_wrap=True)
            lab.append("prestige ", P["dim"])
            target = CONFIG["prestige_depth"]
            lab.append(f"{min(st.max_depth, target):,.0f}/{target:,}m", P["text"])
            if st.can_prestige():
                lab.append("  READY", f"bold {P['yellow']}")
            out += [lab, bar(min(1.0, st.max_depth / target), w, P["purple"], P["yellow"])]
            return out

        return card(Dyn(draw), "Telemetry", P["cyan"])

    def render_inventory(self):
        st = self.state
        t = Table(box=None, expand=True, show_header=False, padding=(0, 1))
        t.add_column(ratio=1, no_wrap=True, overflow="crop" if ASCII_MODE else "ellipsis")
        t.add_column(justify="right", no_wrap=True)
        t.add_column(justify="right", no_wrap=True)
        total = 0
        for oid, ore in ORES.items():
            n = st.ores.get(oid, 0)
            if n > 0 or oid in st.found_ore_types:
                val = n * ore["base_value"]
                total += val
                t.add_row(Text.assemble((glyph("◆ ", "* "), ore["color"]), (ore["name"], P["text"])),
                          Text(f"{n:,}", P["green"]), Text(f"${self.format_number(val)}", P["yellow"]))
            else:
                t.add_row(Text.assemble((glyph("◇ ", ". "), P["dim"]), (f"???  {ore['depth']:,}m", P["dim"])), "", "")
        t.add_row("", Text("total", P["dim"]), Text(f"${self.format_number(total)}", f"bold {P['green']}"))
        active_artifacts = sum(st.artifacts.values())
        return card(t, "Inventory", P["purple"], subtitle=f"{active_artifacts} artifacts" if active_artifacts else None)

    def render_messages(self):
        def draw(w, h):
            msgs = self.messages[-max(1, h):]
            if not msgs:
                return [Text("no events yet", style=P["dim"])]
            out = []
            for m in msgs:
                t = ascii_text(Text.from_markup(m))
                t.no_wrap = True
                t.overflow = "crop" if ASCII_MODE else "ellipsis"
                out.append(t)
            return out

        return card(Dyn(draw), "Log", P["blue"])

    # ── Upgrades ──
    def render_upgrades_screen(self):
        st = self.state
        t = Table(box=None, expand=True, padding=(0, 1), header_style=f"bold {P['dim']}")
        t.add_column("", width=1)
        t.add_column("upgrade", ratio=3, no_wrap=True, overflow="crop" if ASCII_MODE else "ellipsis")
        t.add_column("level", min_width=14, no_wrap=True)
        t.add_column("cost", justify="right", no_wrap=True)
        t.add_column("effect", ratio=4, no_wrap=True, overflow="crop" if ASCII_MODE else "ellipsis")
        for i, (uid, upg) in enumerate(UPGRADES.items()):
            lvl, mx = st.upgrades[uid], upg["max_level"]
            maxed = lvl >= mx
            cost = int(upg["base_cost"] * (upg["cost_mult"] ** lvl))
            afford = not maxed and st.credits >= cost
            sel = i == self.selected_index
            if maxed:
                cost_txt = Text("MAX", P["dim"])
            else:
                cost_txt = Text("$" + self.format_number(cost), f"bold {P['green']}" if afford else P["red"])
            lvl_bar = bar(lvl / mx, 6, P["blue"], P["cyan"])
            lvl_bar.append(f" {lvl}/{mx}", P["dim"])
            t.add_row(
                Text(glyph("▸", ">") if sel else " ", P["cyan"]),
                Text(upg["name"], f"bold {P['text']}" if sel else P["text"]),
                lvl_bar, cost_txt, Text(upg["desc"], P["dim"]),
                style=Style(bgcolor=P["sel"]) if sel else None,
            )
        return card(t, "Upgrades", P["yellow"])

    # ── Prestige ──
    def render_prestige_screen(self):
        st = self.state
        summary = Text.assemble(
            ("level ", P["dim"]), (f"P{st.prestige_level}", f"bold {P['purple']}"),
            ("   points ", P["dim"]), (str(st.prestige_points), f"bold {P['green']}"),
            ("   resets ", P["dim"]), (str(st.total_prestiges), P["text"]),
            ("   best depth ", P["dim"]), (f"{st.max_depth:,.0f}m", P["cyan"]),
        )
        t = Table(box=None, expand=True, padding=(0, 1), header_style=f"bold {P['dim']}")
        t.add_column("", width=1)
        t.add_column("upgrade", ratio=3, no_wrap=True, overflow="crop" if ASCII_MODE else "ellipsis")
        t.add_column("level", justify="right", no_wrap=True)
        t.add_column("cost", justify="right", no_wrap=True)
        t.add_column("effect", ratio=4, no_wrap=True, overflow="crop" if ASCII_MODE else "ellipsis")
        for i, (uid, upg) in enumerate(PRESTIGE_UPGRADES.items()):
            lvl = st.prestige_upgrades[uid]
            maxed = lvl >= upg["max"]
            afford = not maxed and st.prestige_points >= upg["cost"]
            sel = i == self.selected_index
            cost_txt = Text("MAX", P["dim"]) if maxed else Text(f"{upg['cost']} PP", f"bold {P['green']}" if afford else P["red"])
            t.add_row(
                Text(glyph("▸", ">") if sel else " ", P["cyan"]),
                Text(upg["name"], f"bold {P['text']}" if sel else P["text"]),
                Text(f"{lvl}/{upg['max']}", P["text"]), cost_txt, Text(upg["desc"], P["dim"]),
                style=Style(bgcolor=P["sel"]) if sel else None,
            )
        if st.can_prestige():
            button = Text(f"  P  PRESTIGE NOW  +{st.prestige_gain()} PP  ", Style(color=P["bg"], bgcolor=P["yellow"], bold=True))
        else:
            button = Text(f"locked {glyph('·', '-')} reach 1,000m ({st.max_depth:,.0f}m so far)", P["dim"])
        return card(Group(summary, Text(""), t, Text(""), button), "Prestige", P["purple"])

    # ── Achievements ──
    def render_achievements_screen(self):
        st = self.state
        t = Table(box=None, expand=True, padding=(0, 1), header_style=f"bold {P['dim']}")
        t.add_column("", width=1, justify="center")
        t.add_column("achievement", ratio=3, no_wrap=True, overflow="crop" if ASCII_MODE else "ellipsis")
        t.add_column("description", ratio=4, no_wrap=True, overflow="crop" if ASCII_MODE else "ellipsis")
        t.add_column("reward", justify="right", no_wrap=True)
        for aid, ach in ACHIEVEMENTS.items():
            done = st.achievements[aid]
            t.add_row(
                Text(glyph("✓", "+") if done else glyph("○", "o"), P["green"] if done else P["dim"]),
                Text(ach["name"], f"bold {P['green']}" if done else P["dim"]),
                Text(ach["desc"], P["text"] if done else P["dim"]),
                Text(f"${ach['reward']:,}", P["yellow"] if done else P["dim"]),
            )
        return card(t, "Achievements", P["yellow"])

    # ── Stats ──
    def render_stats_screen(self):
        st = self.state
        now = time.time()

        def head(s):
            return Text(s, f"bold {P['cyan']}")

        session = kv_table([
            ("this session", self.format_time(now - st.session_start)),
            ("total playtime", self.format_time(st.playtime + now - st.session_start)),
            ("clicks", f"{st.total_clicks:,}"),
        ])
        economy = kv_table([
            ("lifetime credits", f"${self.format_number(st.lifetime_credits)}"),
            ("income", f"${self.format_number(self._income_now())}/s"),
            ("auto-mine", f"{st.auto_mine_rate:.2f} blocks/s"),
            ("prestiges", str(st.total_prestiges)),
        ])
        mining = kv_table([
            ("blocks mined", f"{st.blocks_mined:,}"),
            ("artifacts", f"{st.artifacts_found:,}"),
            ("ore types", f"{len(st.found_ore_types)}/{len(ORES)}"),
            ("max depth", f"{st.max_depth:,.0f}m"),
        ])
        power = kv_table([
            ("hash power", f"{self.format_number(st.hash_power)} H/s"),
            ("efficiency", f"{st.efficiency:.2f}x"),
            ("rare chance", f"{st.rare_chance * 100:.2f}%"),
        ])
        artifact_rows = [(data["name"], f"x{st.artifacts.get(key, 0)}{glyph(' — ', ' - ')}{data['desc']}")
                         for key, data in ARTIFACTS.items() if st.artifacts.get(key, 0)]
        artifact_list = kv_table(artifact_rows or [("No active artifacts", "mine to discover")])
        g = Table.grid(expand=True, padding=(0, 3))
        g.add_column(ratio=1)
        g.add_column(ratio=1)
        g.add_row(Group(head("Session"), session, Text(""), head("Economy"), economy),
                  Group(head("Mining"), mining, Text(""), head("Power"), power,
                        Text(""), head("Artifacts"), artifact_list))
        return card(g, "Stats", P["blue"])

    # ── Side detail card (upgrades / prestige / achievements) ──
    def render_detail(self):
        st = self.state

        def draw(w, h):
            out = []
            scr = self.current_screen
            if scr == "upgrades":
                uid = list(UPGRADES)[min(self.selected_index, len(UPGRADES) - 1)]
                upg = UPGRADES[uid]
                lvl, mx = st.upgrades[uid], upg["max_level"]
                out += [Text(upg["name"], f"bold {P['cyan']}"), Text(upg["desc"], P["dim"]), Text("")]
                if lvl >= mx:
                    out.append(Text("fully upgraded", P["purple"]))
                else:
                    cost = int(upg["base_cost"] * (upg["cost_mult"] ** lvl))
                    frac = min(1.0, st.credits / cost)
                    out.append(Text.assemble(("funds ", P["dim"]), (f"${self.format_number(st.credits)}", P["text"]),
                                             (" / ", P["dim"]), (f"${self.format_number(cost)}", P["yellow"])))
                    out.append(bar(frac, w, P["orange"], P["green"]))
                    out.append(Text(""))
                    out.append(Text("enter  buy", P["green"]) if frac >= 1 else Text("not enough credits", P["red"]))
            elif scr == "prestige":
                uid = list(PRESTIGE_UPGRADES)[min(self.selected_index, len(PRESTIGE_UPGRADES) - 1)]
                upg = PRESTIGE_UPGRADES[uid]
                lvl = st.prestige_upgrades[uid]
                out += [Text(upg["name"], f"bold {P['cyan']}"), Text(upg["desc"], P["dim"]), Text("")]
                if lvl >= upg["max"]:
                    out.append(Text("max level", P["purple"]))
                else:
                    frac = min(1.0, st.prestige_points / upg["cost"])
                    out.append(Text.assemble(("points ", P["dim"]), (str(st.prestige_points), P["text"]),
                                             (" / ", P["dim"]), (str(upg["cost"]), P["yellow"])))
                    out.append(bar(frac, w, P["purple"], P["yellow"]))
                out.append(Text(""))
                if st.can_prestige():
                    out.append(Text(f"p  prestige now  (+{st.prestige_gain()} pp)", f"bold {P['yellow']}"))
                else:
                    out.append(Text(f"prestige locked  {st.max_depth:,.0f}/1,000m", P["dim"]))
            else:
                done = sum(1 for v in st.achievements.values() if v)
                n = len(ACHIEVEMENTS)
                out += [Text.assemble(("unlocked ", P["dim"]), (f"{done}/{n}", f"bold {P['yellow']}")),
                        bar(done / n, w, P["yellow"], P["orange"]), Text("")]
                nxt = [a for k, a in ACHIEVEMENTS.items() if not st.achievements[k]]
                if nxt:
                    out += [Text("next up", P["dim"]), Text(nxt[0]["name"], f"bold {P['text']}"), Text(nxt[0]["desc"], P["dim"])]
                else:
                    out.append(Text("all achievements unlocked", P["purple"]))
            return out[:h]

        return card(Dyn(draw), "Details", P["cyan"])

    def make_layout(self):
        w, h = self.console.size
        self._size = (w, h)
        if w < 40 or h < 12:
            return Align.center(Text(f"Terminal too small ({w}x{h}) {glyph('—', '-')} need at least 40x12", style=P["yellow"]), vertical="middle")

        compact = w < 60 or h < 20
        medium = not compact and w < 100
        if compact:
            root = Layout()
            root.split_column(
                Layout(self.render_header(compact=True), name="header", size=1),
                Layout(name="body"),
                Layout(self.render_footer(compact=True), name="footer", size=2),
            )
            screens = {
                "main": self.render_mine_view,
                "upgrades": self.render_upgrades_screen,
                "prestige": self.render_prestige_screen,
                "achievements": self.render_achievements_screen,
                "stats": self.render_stats_screen,
            }
            root["body"].update(screens[self.current_screen]())
            return root

        root = Layout()
        root.split_column(
            Layout(self.render_header(), name="header", size=3),
            Layout(name="body"),
            Layout(self.render_footer(), name="footer", size=1),
        )
        body = root["body"]
        if self.current_screen == "main":
            body.split_row(Layout(self.render_mine_view(), name="mine", ratio=3), Layout(name="side", ratio=2))
            side = root["side"]
            if medium:
                # One stacked telemetry/inventory column; the log yields when space runs out.
                side.split_column(
                    Layout(self.render_telemetry(), name="tele", size=6),
                    Layout(self.render_inventory(), name="inv", size=len(ORES) + 3),
                    Layout(self.render_messages(), name="log"),
                )
            else:
                side.split_column(
                    Layout(self.render_telemetry(), name="tele", size=8),
                    Layout(self.render_inventory(), name="inv", size=len(ORES) + 3),
                    Layout(self.render_messages(), name="log"),
                )
        else:
            screens = {
                "upgrades": self.render_upgrades_screen,
                "prestige": self.render_prestige_screen,
                "achievements": self.render_achievements_screen,
                "stats": self.render_stats_screen,
            }
            body.split_row(Layout(screens[self.current_screen](), name="main", ratio=3), Layout(name="side", ratio=2))
            if self.current_screen in ("upgrades", "prestige", "achievements"):
                root["side"].split_column(
                    Layout(self.render_detail(), name="detail", size=11),
                    Layout(self.render_messages(), name="log"),
                )
            else:
                root["side"].update(self.render_messages())
        return root

    # ─── Input Handling ───
    def handle_key(self, key: str):
        key = key.lower()

        # Global keys
        if key == "q":
            self.running = False
            return
        if key == "s":
            self.save_game()
            self.add_message("[green]Game saved![/]")
            return
        # Screen switching
        screen_keys = {"1": "main", "2": "upgrades", "3": "prestige", "4": "achievements", "5": "stats"}
        if key in ("tab", "backtab"):
            screens = list(screen_keys.values())
            direction = -1 if key == "backtab" else 1
            self.current_screen = screens[(screens.index(self.current_screen) + direction) % len(screens)]
            self.selected_index = 0
            return
        if key in screen_keys:
            self.current_screen = screen_keys[key]
            self.selected_index = 0
            return
        if key in (" ", "space", "enter", "m") and self.current_screen == "main":
            self.mine_click()
            return

        # Screen-specific
        if self.current_screen == "upgrades":
            self.handle_upgrades_key(key)
        elif self.current_screen == "prestige":
            self.handle_prestige_key(key)
        elif self.current_screen == "achievements":
            self.selected_index = min(self.selected_index, len(ACHIEVEMENTS) - 1)

    def handle_upgrades_key(self, key: str):
        upgrades_list = list(UPGRADES.keys())
        if key in ("up", "k"):
            self.selected_index = max(0, self.selected_index - 1)
        elif key in ("down", "j"):
            self.selected_index = min(len(upgrades_list) - 1, self.selected_index + 1)
        elif key in ("enter", " ", "space", "b"):
            uid = upgrades_list[self.selected_index]
            if self.state.buy_upgrade(uid):
                self.add_message(f"[green]Upgraded {UPGRADES[uid]['name']}![/]")
                self.recalculate()
            else:
                upg = UPGRADES[uid]
                level = self.state.upgrades[uid]
                if level >= upg["max_level"]:
                    self.add_message("[yellow]Already max level![/]")
                else:
                    cost = int(upg["base_cost"] * (upg["cost_mult"] ** level))
                    self.add_message(f"[red]Need ${cost:,} credits![/]")

    def handle_prestige_key(self, key: str):
        prestige_list = list(PRESTIGE_UPGRADES.keys())
        if key in ("up", "k"):
            self.selected_index = max(0, self.selected_index - 1)
        elif key in ("down", "j"):
            self.selected_index = min(len(prestige_list) - 1, self.selected_index + 1)
        elif key in ("enter", " ", "space", "b"):
            uid = prestige_list[self.selected_index]
            if self.state.buy_prestige_upgrade(uid):
                self.add_message(f"[green]Purchased {PRESTIGE_UPGRADES[uid]['name']}![/]")
                self.recalculate()
            else:
                upg = PRESTIGE_UPGRADES[uid]
                level = self.state.prestige_upgrades[uid]
                if level >= upg["max"]:
                    self.add_message("[yellow]Already max level![/]")
                else:
                    self.add_message(f"[red]Need {upg['cost']} prestige points![/]")
        elif key == "p":
            if self.state.can_prestige():
                gained = self.state.do_prestige()
                self.add_message(f"[bold yellow]PRESTIGE! Gained {gained} prestige points![/]")
                self.recalculate()
            else:
                self.add_message("[red]Reach 1,000m first![/]")

    def mine_click(self):
        prev_max = self.state.max_depth
        self._last_mine = time.time()
        result = self.state.mine_manual()
        self.state.total_clicks += 1

        # Visual feedback
        ore = ORES[result["ore"]]
        ox, oy = self._geom
        for _ in range(4):
            self.spawn_particle(ox, oy + 1, random.choice("✦·*"), ore["color"])
        self.particles = self.particles[-150:]

        mined = ", ".join(f"{amount}x {ORES[key]['name']}" for key, amount in result["ores"].items())
        rare_tag = f" [bold yellow]✦ {result['rare_blocks']} RARE![/]" if result["rare"] else ""
        self.add_message(
            f"[green]Mined {mined}[/] [cyan](+${result['value']:,.0f}, "
            f"+{result['depth']:.2f}m)[/]{rare_tag}"
        )
        self._after_production(prev_max, result)

    def _after_production(self, prev_max: float, result: Dict[str, Any]):
        for artifact, amount in result["artifacts"].items():
            self.add_message(f"[bold magenta]◆ ARTIFACT: {ARTIFACTS[artifact]['name']} x{amount} — {ARTIFACTS[artifact]['desc']}[/]")
        for ach in self.state.check_achievements():
            self.add_message(f"[bold yellow]★ ACHIEVEMENT UNLOCKED: {ACHIEVEMENTS[ach]['name']}![/] [green]+${ACHIEVEMENTS[ach]['reward']:,}[/]")
        if prev_max < 100 <= self.state.max_depth:
            self.add_message("[cyan]Milestone: Reached 100m depth![/]")
        if prev_max < CONFIG["prestige_depth"] <= self.state.max_depth:
            self.add_message(f"[bold magenta]Milestone: Reached {CONFIG['prestige_depth']}m! Prestige available![/]")

    # ─── Utility ───
    def format_number(self, n: float) -> str:
        if n >= 1e12:
            return f"{n/1e12:.2f}T"
        elif n >= 1e9:
            return f"{n/1e9:.2f}B"
        elif n >= 1e6:
            return f"{n/1e6:.2f}M"
        elif n >= 1e3:
            return f"{n/1e3:.2f}K"
        else:
            return f"{n:,.0f}"

    def format_time(self, seconds: float) -> str:
        td = timedelta(seconds=int(seconds))
        return str(td)

    # ─── Main Loop ───
    def run(self):
        try:
            fd = sys.stdin.fileno()
            is_tty = os.isatty(fd)
        except (AttributeError, OSError, ValueError):
            fd, is_tty = None, False
        if not is_tty or not self.console.is_terminal:
            self.console.print(self.make_layout())
            self.console.print("[dim]Non-interactive mode: one frame only; save unchanged. Use a TTY to play.[/]")
            return
        try:
            old_term = termios.tcgetattr(fd)
        except (OSError, termios.error):
            self.console.print(self.make_layout())
            self.console.print("[yellow]Could not read terminal settings; rendered one frame without saving.[/]")
            return

        self._key_queue = queue.Queue()
        self._terminal_fd, self._old_term = fd, old_term
        atexit.register(self._restore_terminal)
        try:
            tty.setcbreak(fd)  # keeps Ctrl+C working, no echo, no line buffering
            threading.Thread(target=self._input_loop, args=(fd,), daemon=True).start()
            self._install_resize_handler()

            frame = 1 / 20
            next_t = last_tick = time.perf_counter()
            with Live(self.make_layout(), console=self.console, screen=True, auto_refresh=False) as live:
                while self.running:
                    while not self._key_queue.empty():
                        self.handle_key(self._key_queue.get_nowait())

                    if self._resized or self.console.size != self._size:
                        self._resized = False
                        self._size = self.console.size
                        live.update(self.make_layout(), refresh=True)

                    self.update_particles()
                    self._sample_income()

                    # Auto-miner performs the same ore, depth, and artifact rolls as clicking.
                    now = time.perf_counter()
                    elapsed = max(0.0, now - last_tick)
                    last_tick = now
                    prev_max = self.state.max_depth
                    auto = self.state.advance_auto(elapsed)
                    if auto["blocks"]:
                        self._after_production(prev_max, auto)
                        self._auto_blocks += auto["blocks"]
                        self._auto_value += auto["value"]
                        self._auto_depth += auto["depth"]
                    self.tick_timer += elapsed
                    if self.tick_timer >= 1.0:
                        if self._auto_blocks:
                            self.add_message(f"[dim]Auto:[/] {self._auto_blocks:,} blocks, +${self._auto_value:,.0f}, +{self._auto_depth:.1f}m")
                        self.tick_timer = 0.0
                        self._auto_blocks = 0
                        self._auto_value = self._auto_depth = 0.0

                    live.update(self.make_layout(), refresh=True)
                    next_t += frame
                    time.sleep(max(0.0, next_t - time.perf_counter()))
        except KeyboardInterrupt:
            pass
        finally:
            self._restore_terminal()
            atexit.unregister(self._restore_terminal)
            self.save_game()

        self.console.print("[green]Thanks for playing! Progress saved.[/]")

    def _input_loop(self, fd: int):
        """Background thread: read raw bytes, split into keys (handles key repeat and Esc)."""
        while self.running:
            try:
                ready, _, _ = select.select([fd], [], [], 0.1)
                if not ready:
                    continue
                data = os.read(fd, 64)
            except (OSError, ValueError):
                break
            if not data:
                self.running = False
                break
            for key in parse_keys(data):
                self._key_queue.put(key)
        self.running = False


def main():
    parser = argparse.ArgumentParser(description="Neural Miner: Depths — a terminal idle mining game")
    parser.add_argument("--ascii", action="store_true", help="use ASCII-only glyphs (also NEURAL_MINER_ASCII=1)")
    args = parser.parse_args()
    game = MinerGame(ascii_mode=True if args.ascii else None)
    game.run()


if __name__ == "__main__":
    main()