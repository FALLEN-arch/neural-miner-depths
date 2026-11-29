# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Responsive wide / medium / compact layout selection."""

from rich.align import Align
from rich.layout import Layout
from rich.text import Text

from ..config import ORES
from .theme import P, glyph


class LayoutMixin:
    """make_layout picks the layout tier. Mixed into MinerGame."""

    def make_layout(self):
        w, h = self.console.size
        self._size = (w, h)
        if w < 40 or h < 12:
            return Align.center(Text(f"Terminal too small ({w}x{h}) {glyph('—', '-')} need at least 40x12", style=P["yellow"]), vertical="middle")
        if self.offline_summary_visible:
            return self.render_offline_summary_screen()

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
                "settings": self.render_settings_screen,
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
                "settings": self.render_settings_screen,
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
