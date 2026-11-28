#!/usr/bin/env python3
"""
⛏️  NEURAL MINER: DEPTHS — A Mining Idle Game
Beautiful TUI game with progression, upgrades, prestige, achievements
Pure single-player — no network, no crypto, just fun
"""

import json
import random
import time
import os
import sys
import select
import signal
import threading
import queue
import termios
import tty
from collections import deque
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict
from pathlib import Path

from rich import box
from rich.text import Text
from rich.align import Align
from rich.panel import Panel
from rich.console import Console, Group
from rich.columns import Columns
from rich.table import Table
from rich.progress import Progress, BarColumn, TextColumn
from rich.live import Live
from rich.layout import Layout
from rich.style import Style
from rich.prompt import Prompt, Confirm

# ─── Constants & Data ───
SAVE_PATH = Path.home() / ".neural_miner_save.json"
VERSION = "1.0.0"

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

# ─── Game Data ───
ORES = {
    "neuralite": {"name": "Neuralite", "base_value": 1, "color": "#00ffff", "rarity": "common", "depth": 0},
    "quantum": {"name": "Quantum Crystal", "base_value": 5, "color": "#ff00ff", "rarity": "uncommon", "depth": 50},
    "void": {"name": "Void Essence", "base_value": 25, "color": "#8800ff", "rarity": "rare", "depth": 200},
    "temporal": {"name": "Temporal Shard", "base_value": 100, "color": "#ff6600", "rarity": "epic", "depth": 500},
    "asymptotic": {"name": "Asymptotic Core", "base_value": 500, "color": "#ffff00", "rarity": "legendary", "depth": 1000},
    "singularity": {"name": "Singularity Fragment", "base_value": 2500, "color": "#ff0088", "rarity": "mythic", "depth": 2500},
}

UPGRADES = {
    "drill_power": {"name": "Drill Power", "base_cost": 10, "cost_mult": 1.5, "max_level": 100, "effect": "hash_power", "desc": "+10% mining speed per level"},
    "drill_efficiency": {"name": "Drill Efficiency", "base_cost": 25, "cost_mult": 1.6, "max_level": 50, "effect": "efficiency", "desc": "+5% ore yield per level"},
    "cooling": {"name": "Cooling System", "base_cost": 50, "cost_mult": 1.7, "max_level": 30, "effect": "depth_bonus", "desc": "Unlocks deeper layers"},
    "scanner": {"name": "Ore Scanner", "base_cost": 100, "cost_mult": 1.8, "max_level": 20, "effect": "rare_find", "desc": "+2% rare ore chance per level"},
    "auto_mine": {"name": "Auto-Miner", "base_cost": 500, "cost_mult": 2.0, "max_level": 10, "effect": "auto_speed", "desc": "Mines while offline"},
    "quantum_core": {"name": "Quantum Core", "base_cost": 5000, "cost_mult": 2.5, "max_level": 5, "effect": "quantum_boost", "desc": "x2 all production"},
    "void_reactor": {"name": "Void Reactor", "base_cost": 50000, "cost_mult": 3.0, "max_level": 3, "effect": "void_boost", "desc": "x5 void+ ore rates"},
}

PRESTIGE_UPGRADES = {
    "neural_link": {"name": "Neural Link", "cost": 1, "max": 10, "desc": "+10% global speed per level"},
    "quantum_entanglement": {"name": "Quantum Entanglement", "cost": 3, "max": 5, "desc": "+25% rare ore chance"},
    "void_walker": {"name": "Void Walker", "cost": 5, "max": 3, "desc": "Start at depth 100"},
    "time_dilation": {"name": "Time Dilation", "cost": 10, "max": 1, "desc": "Offline progress x2"},
}

ACHIEVEMENTS = {
    "first_ore": {"name": "First Strike", "desc": "Mine your first ore", "reward": 100},
    "depth_100": {"name": "Deep Diver", "desc": "Reach depth 100", "reward": 500},
    "depth_1000": {"name": "Abyssal Explorer", "desc": "Reach depth 1000", "reward": 5000},
    "millionaire": {"name": "Neural Millionaire", "desc": "Accumulate 1M credits", "reward": 10000},
    "first_prestige": {"name": "Transcendence", "desc": "Prestige for the first time", "reward": 1000},
    "all_ores": {"name": "Collector", "desc": "Find every ore type", "reward": 10000},
    "max_drill": {"name": "Master Miner", "desc": "Max drill power", "reward": 5000},
}

# ─── Game State ───
@dataclass
class GameState:
    # Resources
    credits: float = 0
    lifetime_credits: float = 0
    ores: Dict[str, int] = field(default_factory=lambda: {k: 0 for k in ORES})

    # Progression
    depth: int = 0
    max_depth: int = 0
    hash_power: float = 1.0
    efficiency: float = 1.0
    rare_chance: float = 0.01

    # Upgrades
    upgrades: Dict[str, int] = field(default_factory=lambda: {k: 0 for k in UPGRADES})
    prestige_upgrades: Dict[str, int] = field(default_factory=lambda: {k: 0 for k in PRESTIGE_UPGRADES})

    # Prestige
    prestige_level: int = 0
    prestige_points: int = 0
    total_prestiges: int = 0

    # Gameplay
    auto_mine_rate: float = 0
    offline_progress: float = 0
    session_start: float = field(default_factory=time.time)
    last_save: float = field(default_factory=time.time)
    playtime: float = 0

    # Achievements
    achievements: Dict[str, bool] = field(default_factory=lambda: {k: False for k in ACHIEVEMENTS})
    found_ore_types: set = field(default_factory=set)

    # Statistics
    total_clicks: int = 0
    blocks_mined: int = 0
    artifacts_found: int = 0

    def calculate_hash_power(self) -> float:
        base = 1.0
        # Drill power
        dp_level = self.upgrades.get("drill_power", 0)
        base *= (1 + dp_level * 0.1)

        # Quantum core
        qc_level = self.upgrades.get("quantum_core", 0)
        base *= (2 ** qc_level)

        # Prestige neural link
        nl_level = self.prestige_upgrades.get("neural_link", 0)
        base *= (1 + nl_level * 0.1)

        return base

    def calculate_efficiency(self) -> float:
        base = 1.0
        de_level = self.upgrades.get("drill_efficiency", 0)
        base *= (1 + de_level * 0.05)
        return base

    def calculate_rare_chance(self) -> float:
        base = 0.01
        s_level = self.upgrades.get("scanner", 0)
        base += s_level * 0.02
        qe_level = self.prestige_upgrades.get("quantum_entanglement", 0)
        base *= (1 + qe_level * 0.25)
        return min(base, 0.5)

    def calculate_auto_speed(self) -> float:
        am_level = self.upgrades.get("auto_mine", 0)
        return am_level * 0.1 * self.hash_power

    def calculate_depth_bonus(self) -> int:
        c_level = self.upgrades.get("cooling", 0)
        vw_level = self.prestige_upgrades.get("void_walker", 0)
        return c_level * 50 + vw_level * 100

    def get_ore_at_depth(self, depth: int) -> str:
        available = [k for k, v in ORES.items() if v["depth"] <= depth]
        if not available:
            return "neuralite"

        # Weight by rarity and depth
        weights = []
        for ore in available:
            ore_data = ORES[ore]
            depth_factor = max(1, (depth - ore_data["depth"]) / 100 + 1)
            rarity_weights = {"common": 100, "uncommon": 30, "rare": 10, "epic": 3, "legendary": 1, "mythic": 0.2}
            weights.append(rarity_weights[ore_data["rarity"]] * depth_factor)

        return random.choices(available, weights=weights)[0]

    def mine_block(self) -> Dict[str, Any]:
        ore = self.get_ore_at_depth(self.depth)
        ore_data = ORES[ore]

        # Calculate yield
        base_yield = 1
        yield_mult = self.efficiency

        # Rare find check
        is_rare = random.random() < self.rare_chance
        if is_rare:
            # Try for better ore
            better_ores = [k for k, v in ORES.items() if v["depth"] > ore_data["depth"] and v["depth"] <= self.depth + 50]
            if better_ores:
                ore = random.choice(better_ores)
                ore_data = ORES[ore]
                yield_mult *= 2

        amount = int(base_yield * yield_mult * random.uniform(0.8, 1.2))
        value = amount * ore_data["base_value"] * (1 + self.depth / 1000)

        self.ores[ore] += amount
        self.credits += value
        self.lifetime_credits += value
        self.blocks_mined += 1
        self.found_ore_types.add(ore)

        # Artifact chance
        artifact = None
        if random.random() < 0.001 * (1 + self.depth / 100):
            artifact = random.choice(["ancient_chip", "quantum_core_fragment", "void_crystal", "temporal_gear"])
            self.artifacts_found += 1

        return {"ore": ore, "amount": amount, "value": value, "artifact": artifact, "rare": is_rare}

    def can_prestige(self) -> bool:
        return self.max_depth >= 1000

    def prestige_gain(self) -> int:
        # Based on max depth and lifetime credits
        depth_bonus = int(self.max_depth / 100)
        credit_bonus = int(self.lifetime_credits / 1_000_000)
        return max(1, depth_bonus + credit_bonus)

    def do_prestige(self):
        gained = self.prestige_gain()
        self.prestige_points += gained
        self.prestige_level += 1
        self.total_prestiges += 1

        # Reset but keep prestige upgrades
        self.credits = 0
        self.depth = 0
        self.max_depth = 0
        self.hash_power = 1.0
        self.efficiency = 1.0
        self.rare_chance = 0.01
        self.upgrades = {k: 0 for k in UPGRADES}
        self.ores = {k: 0 for k in ORES}
        self.auto_mine_rate = 0
        self.session_start = time.time()

        # Apply void walker
        vw = self.prestige_upgrades.get("void_walker", 0)
        if vw > 0:
            self.depth = vw * 100
            self.max_depth = self.depth

        return gained

    def buy_upgrade(self, upgrade_id: str) -> bool:
        if upgrade_id not in UPGRADES:
            return False
        upg = UPGRADES[upgrade_id]
        level = self.upgrades[upgrade_id]
        if level >= upg["max_level"]:
            return False

        cost = int(upg["base_cost"] * (upg["cost_mult"] ** level))
        if self.credits < cost:
            return False

        self.credits -= cost
        self.upgrades[upgrade_id] += 1
        return True

    def buy_prestige_upgrade(self, upgrade_id: str) -> bool:
        if upgrade_id not in PRESTIGE_UPGRADES:
            return False
        upg = PRESTIGE_UPGRADES[upgrade_id]
        level = self.prestige_upgrades[upgrade_id]
        if level >= upg["max"]:
            return False
        if self.prestige_points < upg["cost"]:
            return False

        self.prestige_points -= upg["cost"]
        self.prestige_upgrades[upgrade_id] += 1
        return True

    def check_achievements(self):
        newly_unlocked = []

        if not self.achievements["first_ore"] and self.blocks_mined >= 1:
            self.achievements["first_ore"] = True
            newly_unlocked.append("first_ore")

        if not self.achievements["depth_100"] and self.max_depth >= 100:
            self.achievements["depth_100"] = True
            newly_unlocked.append("depth_100")

        if not self.achievements["depth_1000"] and self.max_depth >= 1000:
            self.achievements["depth_1000"] = True
            newly_unlocked.append("depth_1000")

        if not self.achievements["millionaire"] and self.lifetime_credits >= 1_000_000:
            self.achievements["millionaire"] = True
            newly_unlocked.append("millionaire")

        if not self.achievements["first_prestige"] and self.total_prestiges >= 1:
            self.achievements["first_prestige"] = True
            newly_unlocked.append("first_prestige")

        if not self.achievements["all_ores"] and len(self.found_ore_types) >= len(ORES):
            self.achievements["all_ores"] = True
            newly_unlocked.append("all_ores")

        if not self.achievements["max_drill"] and self.upgrades.get("drill_power", 0) >= UPGRADES["drill_power"]["max_level"]:
            self.achievements["max_drill"] = True
            newly_unlocked.append("max_drill")

        # Grant rewards
        for ach in newly_unlocked:
            self.credits += ACHIEVEMENTS[ach]["reward"]

        return newly_unlocked

    def to_dict(self) -> Dict:
        d = asdict(self)
        d["found_ore_types"] = list(self.found_ore_types)
        d["last_save"] = time.time()
        return d

    @classmethod
    def from_dict(cls, data: Dict) -> "GameState":
        data["found_ore_types"] = set(data.get("found_ore_types", []))
        return cls(**data)


# ─── Theme & UI helpers ───
# Tokyo-Night style palette. Change these and the whole UI re-themes.
P = {
    "bg": "#1a1b26", "sel": "#2f3549", "dim": "#565f89", "text": "#c0caf5",
    "cyan": "#7dcfff", "blue": "#7aa2f7", "purple": "#bb9af7", "green": "#9ece6a",
    "yellow": "#e0af68", "red": "#f7768e", "orange": "#ff9e64", "rock": "#16161e",
}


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
            yield line


def card(body, title=None, color: str = P["dim"], subtitle=None) -> Panel:
    """btop-style rounded panel: title on the top-left border, dimmed border."""
    return Panel(
        body,
        title=Text(f" {title} ", style=f"bold {color}") if title else None,
        title_align="left",
        subtitle=Text(f" {subtitle} ", style=P["dim"]) if subtitle else None,
        subtitle_align="right",
        border_style=mix(color, P["bg"], 0.55),
        box=box.ROUNDED,
        padding=(0, 1),
    )


def kv_table(rows) -> Table:
    t = Table.grid(padding=(0, 2))
    t.add_column(style=P["dim"], no_wrap=True)
    t.add_column(justify="right", style=P["text"], no_wrap=True)
    for k, v in rows:
        t.add_row(k, v)
    return t


# ─── Keyboard parsing ───
KEYMAP = {
    b"\x1b[A": "up", b"\x1b[B": "down", b"\x1b[C": "right", b"\x1b[D": "left",
    b"\x1bOA": "up", b"\x1bOB": "down", b"\x1bOC": "right", b"\x1bOD": "left",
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
        if b in (b"\r", b"\n"):
            keys.append("enter")
        else:
            ch = b.decode("utf-8", "ignore")
            if ch:
                keys.append(ch)
        i += 1
    return keys


# ─── Game Engine ───
class MinerGame:
    def __init__(self):
        self.console = Console()
        self._size = self.console.size
        self.state = GameState()
        self.running = True
        self.current_screen = "main"  # main, upgrades, prestige, achievements, settings
        self.selected_index = 0
        self.messages: List[str] = []
        self.particles: List[Dict] = []
        self.tick_timer = 0
        self.income_hist = deque(maxlen=120)
        self._inc_t = time.time()
        self._inc_last = None
        self._last_mine = 0.0
        self._geom = (40, 10)
        self._resized = False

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

    def recalculate(self):
        self.state.hash_power = self.state.calculate_hash_power()
        self.state.efficiency = self.state.calculate_efficiency()
        self.state.rare_chance = self.state.calculate_rare_chance()
        self.state.auto_mine_rate = self.state.calculate_auto_speed()

    def apply_offline_progress(self):
        now = time.time()
        offline_time = now - self.state.last_save
        if offline_time > 60 and self.state.auto_mine_rate > 0:  # Only if >1 min and have auto-miner
            # Cap at 24 hours
            offline_hours = min(offline_time / 3600, 24)
            td_level = self.state.prestige_upgrades.get("time_dilation", 0)
            mult = 2 if td_level > 0 else 1

            earned = self.state.auto_mine_rate * offline_hours * 3600 * mult
            self.state.credits += earned
            self.state.lifetime_credits += earned
            self.add_message(f"[green]Welcome back! Earned ${earned:,.0f} while away ({offline_hours:.1f}h)[/]")

    def add_message(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.messages.append(f"[dim]{ts}[/] {msg}")
        if len(self.messages) > 50:
            self.messages = self.messages[-50:]

    def save_game(self):
        self.state.playtime += time.time() - self.state.session_start
        self.state.session_start = time.time()
        self.state.last_save = time.time()
        try:
            with open(SAVE_PATH, "w") as f:
                json.dump(self.state.to_dict(), f, indent=2)
        except Exception as e:
            self.add_message(f"[red]Save failed: {e}[/]")

    def load_game(self):
        if SAVE_PATH.exists():
            try:
                with open(SAVE_PATH, "r") as f:
                    data = json.load(f)
                self.state = GameState.from_dict(data)
                self.add_message("[green]Game loaded successfully[/]")
            except Exception as e:
                self.add_message(f"[red]Load failed, starting fresh: {e}[/]")
                self.state = GameState()
        else:
            self.add_message("[cyan]New game started! Press [bold]space[/] to mine[/]")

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
        item("depth ", f"{st.depth:,}m", P["cyan"])
        if not compact:
            item("pow", f"{self.format_number(st.hash_power)} H/s", P["yellow"])
            item("eff", f"{st.efficiency:.2f}x", P["orange"])
        right.rstrip()

        g = Table.grid(expand=True)
        g.add_column(ratio=1, no_wrap=True)
        g.add_column(justify="right", no_wrap=True)
        g.add_row(left, right)
        if compact:
            return g
        return Panel(g, box=box.ROUNDED, border_style=mix(P["cyan"], P["bg"], 0.55), padding=(0, 1))

    def render_footer(self, compact: bool = False):
        tabs = [("1", "Mine", "main"), ("2", "Upgrades", "upgrades"), ("3", "Prestige", "prestige"),
                ("4", "Achievements", "achievements"), ("5", "Stats", "stats")]
        if compact:
            labels = {"main": "Mine", "upgrades": "Up", "prestige": "Prest", "achievements": "Ach", "stats": "Stats"}
            text = Text(no_wrap=True, overflow="ellipsis")
            for i, (k, name, scr) in enumerate(tabs):
                if i:
                    text.append(" · ", P["dim"])
                style = Style(color=P["bg"], bgcolor=P["cyan"], bold=True) if scr == self.current_screen else P["dim"]
                text.append(f"{k} {labels[scr]}", style)
            return text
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
            "main": "space mine",
            "upgrades": "↑↓ select · enter buy",
            "prestige": "↑↓ select · enter buy · p prestige",
        }.get(self.current_screen, "")
        right = Text(f"{hint}{'  ·  ' if hint else ''}s save · q quit ", style=P["dim"], no_wrap=True)
        g = Table.grid(expand=True)
        g.add_column(ratio=1, no_wrap=True)
        g.add_column(justify="right", no_wrap=True)
        g.add_row(left, right)
        return g

    # ── Main screen ──
    def render_mine_view(self):
        return card(Dyn(self._draw_shaft), "Shaft", P["green"], subtitle="space to mine")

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
            d = st.depth + (r - yd) * M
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
                d = st.depth + (r - yd) * M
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
        for k, ch in enumerate(f" ◂ {st.depth:,}m"):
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
                        t.append(run, cur)
                    run, cur = ch, sty
                else:
                    run += ch
            if run:
                t.append(run, cur)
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
                lab.append(f"  {nxt['depth'] - st.depth:,}m", P["dim"])
                out += [lab, bar(frac, w, P["cyan"], nxt["color"])]
            else:
                out += [Text("deepest layer reached", P["purple"]), bar(1.0, w, P["blue"], P["purple"])]

            lab = Text(no_wrap=True)
            lab.append("prestige ", P["dim"])
            lab.append(f"{min(st.max_depth, 1000):,}/1,000m", P["text"])
            if st.can_prestige():
                lab.append("  READY", f"bold {P['yellow']}")
            out += [lab, bar(min(1.0, st.max_depth / 1000), w, P["purple"], P["yellow"])]
            return out

        return card(Dyn(draw), "Telemetry", P["cyan"])

    def render_inventory(self):
        st = self.state
        t = Table(box=None, expand=True, show_header=False, padding=(0, 1))
        t.add_column(ratio=1, no_wrap=True, overflow="ellipsis")
        t.add_column(justify="right", no_wrap=True)
        t.add_column(justify="right", no_wrap=True)
        total = 0
        for oid, ore in ORES.items():
            n = st.ores.get(oid, 0)
            if n > 0 or oid in st.found_ore_types:
                val = n * ore["base_value"]
                total += val
                t.add_row(Text.assemble(("◆ ", ore["color"]), (ore["name"], P["text"])),
                          Text(f"{n:,}", P["green"]), Text(f"${self.format_number(val)}", P["yellow"]))
            else:
                t.add_row(Text.assemble(("◇ ", P["dim"]), (f"???  {ore['depth']:,}m", P["dim"])), "", "")
        t.add_row("", Text("total", P["dim"]), Text(f"${self.format_number(total)}", f"bold {P['green']}"))
        return card(t, "Inventory", P["purple"])

    def render_messages(self):
        def draw(w, h):
            msgs = self.messages[-max(1, h):]
            if not msgs:
                return [Text("no events yet", style=P["dim"])]
            out = []
            for m in msgs:
                t = Text.from_markup(m)
                t.no_wrap = True
                t.overflow = "ellipsis"
                out.append(t)
            return out

        return card(Dyn(draw), "Log", P["blue"])

    # ── Upgrades ──
    def render_upgrades_screen(self):
        st = self.state
        t = Table(box=None, expand=True, padding=(0, 1), header_style=f"bold {P['dim']}")
        t.add_column("", width=1)
        t.add_column("upgrade", ratio=3, no_wrap=True)
        t.add_column("level", min_width=14, no_wrap=True)
        t.add_column("cost", justify="right", no_wrap=True)
        t.add_column("effect", ratio=4, no_wrap=True, overflow="ellipsis")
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
                Text("▸" if sel else " ", P["cyan"]),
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
            ("   best depth ", P["dim"]), (f"{st.max_depth:,}m", P["cyan"]),
        )
        t = Table(box=None, expand=True, padding=(0, 1), header_style=f"bold {P['dim']}")
        t.add_column("", width=1)
        t.add_column("upgrade", ratio=3, no_wrap=True)
        t.add_column("level", justify="right", no_wrap=True)
        t.add_column("cost", justify="right", no_wrap=True)
        t.add_column("effect", ratio=4, no_wrap=True, overflow="ellipsis")
        for i, (uid, upg) in enumerate(PRESTIGE_UPGRADES.items()):
            lvl = st.prestige_upgrades[uid]
            maxed = lvl >= upg["max"]
            afford = not maxed and st.prestige_points >= upg["cost"]
            sel = i == self.selected_index
            cost_txt = Text("MAX", P["dim"]) if maxed else Text(f"{upg['cost']} PP", f"bold {P['green']}" if afford else P["red"])
            t.add_row(
                Text("▸" if sel else " ", P["cyan"]),
                Text(upg["name"], f"bold {P['text']}" if sel else P["text"]),
                Text(f"{lvl}/{upg['max']}", P["text"]), cost_txt, Text(upg["desc"], P["dim"]),
                style=Style(bgcolor=P["sel"]) if sel else None,
            )
        if st.can_prestige():
            button = Text(f"  P  PRESTIGE NOW  +{st.prestige_gain()} PP  ", Style(color=P["bg"], bgcolor=P["yellow"], bold=True))
        else:
            button = Text(f"locked · reach 1,000m ({st.max_depth:,}m so far)", P["dim"])
        return card(Group(summary, Text(""), t, Text(""), button), "Prestige", P["purple"])

    # ── Achievements ──
    def render_achievements_screen(self):
        st = self.state
        t = Table(box=None, expand=True, padding=(0, 1), header_style=f"bold {P['dim']}")
        t.add_column("", width=1, justify="center")
        t.add_column("achievement", ratio=3, no_wrap=True)
        t.add_column("description", ratio=4, no_wrap=True, overflow="ellipsis")
        t.add_column("reward", justify="right", no_wrap=True)
        for aid, ach in ACHIEVEMENTS.items():
            done = st.achievements[aid]
            t.add_row(
                Text("✓" if done else "○", P["green"] if done else P["dim"]),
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
            ("auto-mine", f"${st.auto_mine_rate:.1f}/s"),
            ("prestiges", str(st.total_prestiges)),
        ])
        mining = kv_table([
            ("blocks mined", f"{st.blocks_mined:,}"),
            ("artifacts", f"{st.artifacts_found:,}"),
            ("ore types", f"{len(st.found_ore_types)}/{len(ORES)}"),
            ("max depth", f"{st.max_depth:,}m"),
        ])
        power = kv_table([
            ("hash power", f"{self.format_number(st.hash_power)} H/s"),
            ("efficiency", f"{st.efficiency:.2f}x"),
            ("rare chance", f"{st.rare_chance * 100:.2f}%"),
        ])
        g = Table.grid(expand=True, padding=(0, 3))
        g.add_column(ratio=1)
        g.add_column(ratio=1)
        g.add_row(Group(head("Session"), session, Text(""), head("Economy"), economy),
                  Group(head("Mining"), mining, Text(""), head("Power"), power))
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
                    out.append(Text(f"prestige locked  {st.max_depth:,}/1,000m", P["dim"]))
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
            return Align.center(Text(f"Terminal too small ({w}x{h}) — need at least 40x12", style=P["yellow"]), vertical="middle")

        compact = w < 60 or h < 20
        medium = not compact and w < 100
        if compact:
            root = Layout()
            root.split_column(
                Layout(self.render_header(compact=True), name="header", size=1),
                Layout(name="body"),
                Layout(self.render_footer(compact=True), name="footer", size=1),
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
        if key in (" ", "space") and self.current_screen == "main":
            self.mine_click()
            return

        # Screen switching
        screen_keys = {"1": "main", "2": "upgrades", "3": "prestige", "4": "achievements", "5": "stats"}
        if key in screen_keys:
            self.current_screen = screen_keys[key]
            self.selected_index = 0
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
                self.add_message("[red]Reach depth 1000m first![/]")

    def mine_click(self):
        prev_max = self.state.max_depth
        self._last_mine = time.time()
        result = self.state.mine_block()
        self.state.total_clicks += 1
        self.state.depth += random.randint(1, 3) * max(1, int(self.state.hash_power / 10))
        self.state.max_depth = max(self.state.max_depth, self.state.depth)

        # Visual feedback
        ore = ORES[result["ore"]]
        ox, oy = self._geom
        for _ in range(4):
            self.spawn_particle(ox, oy + 1, random.choice("✦·*"), ore["color"])
        self.particles = self.particles[-150:]

        # Message
        rare_tag = " [bold yellow]✦ RARE![/]" if result["rare"] else ""
        artifact_tag = f" [bold magenta]◆ ARTIFACT: {result['artifact']}[/]" if result["artifact"] else ""
        self.add_message(
            f"[green]Mined {result['amount']}x {ore['name']}[/] "
            f"[cyan](${result['value']:,.0f})[/]{rare_tag}{artifact_tag}"
        )

        # Check achievements
        new_ach = self.state.check_achievements()
        for ach in new_ach:
            self.add_message(f"[bold yellow]★ ACHIEVEMENT UNLOCKED: {ACHIEVEMENTS[ach]['name']}![/] [green]+${ACHIEVEMENTS[ach]['reward']:,}[/]")

        # Depth milestone messages
        if prev_max < 100 <= self.state.max_depth:
            self.add_message("[cyan]Milestone: Reached 100m depth![/]")
        if prev_max < 1000 <= self.state.max_depth:
            self.add_message("[bold magenta]Milestone: Reached 1000m! Prestige available![/]")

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
        fd = sys.stdin.fileno()
        is_tty = os.isatty(fd)
        old_term = termios.tcgetattr(fd) if is_tty else None
        self._key_queue = queue.Queue()
        try:
            if is_tty:
                tty.setcbreak(fd)  # keeps Ctrl+C working, no echo, no line buffering
            threading.Thread(target=self._input_loop, args=(fd,), daemon=True).start()
            self._install_resize_handler()

            frame = 1 / 20
            next_t = time.perf_counter()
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

                    # Auto-mine
                    if self.state.auto_mine_rate > 0:
                        self.tick_timer += frame
                        if self.tick_timer >= 1.0:
                            self.tick_timer = 0
                            earned = self.state.auto_mine_rate
                            self.state.credits += earned
                            self.state.lifetime_credits += earned
                            self.state.depth += random.randint(1, 2)
                            self.state.max_depth = max(self.state.max_depth, self.state.depth)

                    live.update(self.make_layout(), refresh=True)
                    next_t += frame
                    time.sleep(max(0.0, next_t - time.perf_counter()))
        except KeyboardInterrupt:
            pass
        finally:
            self.running = False
            self._restore_resize_handler()
            if old_term is not None:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_term)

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
                break
            for key in parse_keys(data):
                self._key_queue.put(key)


def main():
    game = MinerGame()
    game.run()


if __name__ == "__main__":
    main()