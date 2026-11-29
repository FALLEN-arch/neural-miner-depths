# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Keyboard parsing and the input-handling mixin."""

import os
import select
from typing import List

from ..config import ACHIEVEMENTS, PRESTIGE_UPGRADES, UPGRADES
from . import theme
from .theme import AUTOSAVE_INTERVALS, SCREENS, THEME_LABELS, THEME_OVERRIDES, apply_theme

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


# ─── Input Handling ───
# Row counts per selectable screen, so a remembered selection can be clamped.
SCREEN_ROWS = {
    "upgrades": lambda: len(UPGRADES),
    "prestige": lambda: len(PRESTIGE_UPGRADES),
    "achievements": lambda: len(ACHIEVEMENTS),
    "settings": lambda: 3,
}


class InputMixin:
    """Key handling and the background input thread. Mixed into MinerGame."""

    def _switch_screen(self, screen: str):
        """Switch screens, keeping one remembered selection position per screen."""
        if not hasattr(self, "_selections"):
            self._selections = {}
        self._selections[self.current_screen] = self.selected_index
        self.current_screen = screen
        remembered = self._selections.get(screen, 0)
        count = SCREEN_ROWS.get(screen, lambda: 0)()
        self.selected_index = min(remembered, count - 1) if count else 0

    def handle_key(self, key: str):
        key = key.lower()

        if self.offline_summary_visible and key != "q":
            self.offline_summary_visible = False
            return

        # Global keys
        if key == "q":
            self.running = False
            return
        if key == "s":
            self.save_game()
            self.add_message("[green]Game saved![/]")
            return
        # Screen switching
        screen_keys = SCREENS
        if key in ("tab", "backtab"):
            screens = list(screen_keys.values())
            direction = -1 if key == "backtab" else 1
            self._switch_screen(screens[(screens.index(self.current_screen) + direction) % len(screens)])
            return
        if key in screen_keys:
            self._switch_screen(screen_keys[key])
            return
        if key == "m":  # mine from any screen
            self.mine_click()
            return
        if key in (" ", "space", "enter") and self.current_screen == "main":
            self.mine_click()
            return

        # Screen-specific
        if self.current_screen == "upgrades":
            self.handle_upgrades_key(key)
        elif self.current_screen == "prestige":
            self.handle_prestige_key(key)
        elif self.current_screen == "settings":
            self.handle_settings_key(key)
        elif self.current_screen == "achievements":
            self.selected_index = min(self.selected_index, len(ACHIEVEMENTS) - 1)

    def handle_settings_key(self, key: str):
        row_count = 3
        if key in ("up", "k"):
            self.selected_index = max(0, self.selected_index - 1)
        elif key in ("down", "j"):
            self.selected_index = min(row_count - 1, self.selected_index + 1)
            return
        elif key in ("left", "h"):
            step = -1
        elif key in ("right", "l", "enter", " ", "space"):
            step = 1
        else:
            return
        settings = self.state.settings
        if self.selected_index == 0:
            themes = list(THEME_OVERRIDES)
            current = settings.get("theme", themes[0])
            if current not in themes:
                current = themes[0]
            settings["theme"] = themes[(themes.index(current) + step) % len(themes)]
            apply_theme(settings["theme"])
            self.add_message(f"[cyan]Theme: {THEME_LABELS[settings['theme']]}[/]")
        elif self.selected_index == 1:
            if self._ascii_locked:
                self.add_message("[yellow]ASCII mode locked by --ascii/env[/]")
                return
            theme.ASCII_MODE = not theme.ASCII_MODE
            settings["ascii"] = theme.ASCII_MODE
            self.add_message(f"[cyan]ASCII glyphs: {'on' if theme.ASCII_MODE else 'off'}[/]")
        else:
            try:
                index = AUTOSAVE_INTERVALS.index(int(settings.get("autosave_interval", 30)))
            except (TypeError, ValueError):
                index = AUTOSAVE_INTERVALS.index(30)
            settings["autosave_interval"] = AUTOSAVE_INTERVALS[(index + step) % len(AUTOSAVE_INTERVALS)]
            interval = settings["autosave_interval"]
            self.add_message(f"[cyan]Autosave: {'off' if not interval else f'every {interval}s'}[/]")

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
