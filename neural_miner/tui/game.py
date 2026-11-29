# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""MinerGame: lifecycle, run loop, and the combined TUI mixins."""

import atexit
import contextlib
import math
import os
import queue
import random
import signal
import sys
import termios
import threading
import time
import tty
from collections import deque
from datetime import datetime
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.live import Live

from ..config import ACHIEVEMENTS, ARTIFACTS, CONFIG, ORES
from ..core.state import GameState
from ..save import SAVE_PATH, load_state, save_state
from . import theme
from .input import InputMixin
from .layout import LayoutMixin
from .screens import ScreensMixin
from .shaft import ShaftMixin
from .theme import (
    ASCII_OVERRIDE,
    THEME_OVERRIDES,
    apply_theme,
    make_console,
)


# ─── Game Engine ───
class MinerGame(ScreensMixin, LayoutMixin, ShaftMixin, InputMixin):
    def __init__(self, console: Optional[Console] = None, ascii_mode: Optional[bool] = None):
        if ascii_mode is not None:
            theme.ASCII_MODE = ascii_mode
        self.console = console if console is not None else make_console()
        self._size = self.console.size
        self.state = GameState()
        self.running = True
        self.current_screen = "main"  # main, upgrades, prestige, achievements, stats, settings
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
        self.offline_summary_visible = False
        # App-run session clock; state.session_start is reset by autosave bookkeeping.
        self.session_started = time.time()
        self.toast = None
        self.toast_queue = deque()
        self._last_autosave = time.monotonic()
        self._terminal_fd: Optional[int] = None
        self._old_term = None
        self._previous_winch = None

        # Load save and preferences. CLI/environment ASCII always wins at launch.
        self.load_game()
        settings = self.state.settings
        if settings.get("theme") not in THEME_OVERRIDES:
            settings["theme"] = "tokyo-night"
        apply_theme(settings["theme"])
        if ascii_mode is None and not ASCII_OVERRIDE:
            theme.ASCII_MODE = settings.get("ascii") is True
        self._ascii_locked = bool(ascii_mode) or ASCII_OVERRIDE
        try:
            settings["autosave_interval"] = max(0, int(settings["autosave_interval"]))
        except (KeyError, TypeError, ValueError, OverflowError):
            settings["autosave_interval"] = 30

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
            with contextlib.suppress(OSError, ValueError):
                signal.signal(signal.SIGWINCH, previous)
        self._previous_winch = None

    def _restore_terminal(self):
        """Idempotent crash/exit hook; safe to call from finally and atexit."""
        self.running = False
        self._restore_resize_handler()
        if self._terminal_fd is not None and self._old_term is not None:
            with contextlib.suppress(OSError, termios.error):
                termios.tcsetattr(self._terminal_fd, termios.TCSADRAIN, self._old_term)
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
            self.offline_summary_visible = True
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

    def queue_toast(self, text: str, duration: float = 5.0, label: str = "Achievement"):
        self.toast_queue.append({"text": text, "duration": duration, "label": label})

    def current_toast(self):
        """Return one transient achievement toast, advancing the queue on expiry."""
        if self.offline_summary_visible:
            return None
        now = time.monotonic()
        while self.toast is None or now >= self.toast["expires"]:
            if not self.toast_queue:
                self.toast = None
                return None
            self.toast = self.toast_queue.popleft()
            self.toast["expires"] = now + self.toast["duration"]
        return self.toast

    def _maybe_autosave(self):
        interval = self.state.settings.get("autosave_interval", 30)
        now = time.monotonic()
        if interval > 0 and now - self._last_autosave >= interval:
            self._last_autosave = now
            self.save_game()

    def save_game(self):
        self.state.playtime += time.time() - self.state.session_start
        self.state.session_start = time.time()
        try:
            save_state(self.state, SAVE_PATH)
        except Exception as e:
            self.add_message(f"[red]Save failed: {e}[/]")
        self._last_autosave = time.monotonic()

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
            self.queue_toast(f"{ACHIEVEMENTS[ach]['name']} +${ACHIEVEMENTS[ach]['reward']:,}")
        for ore in ORES.values():
            if prev_max < ore["depth"] <= self.state.max_depth and ore["depth"] > 0:
                self.add_message(f"[bold {ore['color']}]Layer discovered: {ore['name']}![/]")
                self.queue_toast(ore["name"], duration=6.0, label="Layer discovered")
        if prev_max < CONFIG["prestige_depth"] <= self.state.max_depth:
            self.add_message(f"[bold magenta]Milestone: Reached {CONFIG['prestige_depth']}m! Prestige available![/]")

    # ─── Utility ───
    def format_power(self, n: float) -> str:
        """Hash-power display: keep one decimal under 1K so small bonuses stay visible."""
        if n < 1000:
            return f"{n:,.1f}"
        return self.format_number(n)

    def format_number(self, n: float) -> str:
        """Compact smooth notation: full digits under 1K, then 3 significant digits."""
        if n < 1000:
            return f"{n:,.0f}"
        units = ("K", "M", "B", "T", "Q", "Qi", "Sx", "Sp")
        step = int(math.log10(n) // 3)
        if step > len(units):  # beyond Sp: scientific keeps it short and honest
            return f"{n:.2e}"
        value = n / 1000 ** step
        digits = 2 if value < 10 else 1 if value < 100 else 0
        if round(value, digits) >= 1000:  # 999.5K -> 1.00M, never "1000K"
            step += 1
            if step > len(units):
                return f"{n:.2e}"
            value /= 1000
            digits = 2 if value < 10 else 1 if value < 100 else 0
        return f"{value:.{digits}f}{units[step - 1]}"

    def format_time(self, seconds: float) -> str:
        seconds = max(0, int(seconds))
        hours, rem = divmod(seconds, 3600)
        minutes, secs = divmod(rem, 60)
        if hours >= 24:
            days, hours = divmod(hours, 24)
            return f"{days}d {hours}h {minutes:02d}m"
        if hours:
            return f"{hours}h {minutes:02d}m"
        if minutes:
            return f"{minutes}m {secs:02d}s"
        return f"{secs}s"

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
                    self._maybe_autosave()
                    if self.tick_timer >= 10.0:  # throttled: 1s spam buried event messages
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
