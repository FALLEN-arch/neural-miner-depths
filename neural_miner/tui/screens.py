# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""One render method per screen, plus telemetry/inventory/log panels."""

import time

from rich import box
from rich.align import Align
from rich.console import Group
from rich.layout import Layout
from rich.panel import Panel
from rich.style import Style
from rich.table import Table
from rich.text import Text

from ..config import (
    ACHIEVEMENTS,
    ARTIFACTS,
    CONFIG,
    ORES,
    PRESTIGE_UPGRADES,
    UPGRADES,
)
from . import theme
from .theme import (
    SCREEN_LABELS,
    SCREENS,
    THEME_LABELS,
    Dyn,
    P,
    ascii_text,
    bar,
    card,
    crop_tables,
    glyph,
    gradient,
    kv_table,
    mix,
    sparkline,
)


class ScreensMixin:
    """All render_* screens. Mixed into MinerGame."""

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
            item("pow", f"{self.format_power(st.hash_power)} H/s", P["yellow"])
            item("eff", f"{st.efficiency:.2f}x", P["orange"])
        right.rstrip()
        toast = self.current_toast()
        if toast:
            label = toast.get("label", "Achievement")
            right = Text(
                f"{glyph('★', '*')} {label}: {toast['text']}",
                style=f"bold {P['yellow']}", no_wrap=True,
                overflow="crop" if theme.ASCII_MODE else "ellipsis",
            )

        g = Table.grid(expand=True)
        g.add_column(ratio=1, no_wrap=True)
        g.add_column(justify="right", no_wrap=True)
        g.add_row(left, right)
        crop_tables(g)
        if compact:
            return g
        return Panel(
            g,
            title=Text(f" {toast.get('label', 'Achievement')} ", f"bold {P['yellow']}") if toast else None,
            box=box.ASCII if theme.ASCII_MODE else box.ROUNDED,
            border_style=P["yellow"] if toast else mix(P["cyan"], P["bg"], 0.55),
            padding=(0, 1),
        )

    def render_footer(self, compact: bool = False):
        tabs = [(key, SCREEN_LABELS[screen], screen) for key, screen in SCREENS.items()]
        if compact:
            labels = {"main": "Mine", "upgrades": "Up", "prestige": "Prest",
                      "achievements": "Ach", "stats": "Stats", "settings": "Set"}
            tiny = self.console.size.width < 50
            if tiny:
                labels = {"main": "M", "upgrades": "U", "prestige": "P",
                          "achievements": "A", "stats": "S", "settings": "Cfg"}
            text = Text(no_wrap=True, overflow="crop" if theme.ASCII_MODE else "ellipsis")
            for i, (k, _name, scr) in enumerate(tabs):
                if i:
                    text.append(" " if tiny else glyph(" · ", " | "), P["dim"])
                style = Style(color=P["bg"], bgcolor=P["cyan"], bold=True) if scr == self.current_screen else P["dim"]
                text.append(f"{k}{labels[scr]}" if tiny else f"{k} {labels[scr]}", style)
            return Group(text, Text({
                "main": "Enter mine | s save | q quit",
                "upgrades": "b buy | s save | q quit",
                "prestige": "b buy | p prestige | s save | q quit",
                "settings": "enter change | s save | q quit",
            }.get(self.current_screen, "1-6 panels | s save | q quit"), style=P["dim"], no_wrap=True, overflow="crop" if theme.ASCII_MODE else "ellipsis"))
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
            "settings": "j/k select · enter/←→ change",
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
        t.add_column(ratio=1, no_wrap=True, overflow="crop" if theme.ASCII_MODE else "ellipsis")
        t.add_column(justify="right", no_wrap=True)
        t.add_column(justify="right", no_wrap=True)
        total = 0
        # Value held uses the same pricing as mining: depth scale x ore-value multiplier.
        unit_mult = (1 + max(0.0, st.depth) / CONFIG["value_depth_scale"]) * st.calculate_value_mult()
        for oid, ore in ORES.items():
            n = st.ores.get(oid, 0)
            if n > 0 or oid in st.found_ore_types:
                val = n * ore["base_value"] * unit_mult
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
                t.overflow = "crop" if theme.ASCII_MODE else "ellipsis"
                out.append(t)
            return out

        return card(Dyn(draw), "Log", P["blue"])

    # ── Upgrades ──
    def render_upgrades_screen(self):
        st = self.state
        t = Table(box=None, expand=True, padding=(0, 1), header_style=f"bold {P['dim']}")
        t.add_column("", width=1)
        t.add_column("upgrade", ratio=3, no_wrap=True, overflow="crop" if theme.ASCII_MODE else "ellipsis")
        t.add_column("level", min_width=14, no_wrap=True)
        t.add_column("cost", justify="right", no_wrap=True)
        t.add_column("effect", ratio=4, no_wrap=True, overflow="crop" if theme.ASCII_MODE else "ellipsis")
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
        t.add_column("upgrade", ratio=3, no_wrap=True, overflow="crop" if theme.ASCII_MODE else "ellipsis")
        t.add_column("level", justify="right", no_wrap=True)
        t.add_column("cost", justify="right", no_wrap=True)
        t.add_column("effect", ratio=4, no_wrap=True, overflow="crop" if theme.ASCII_MODE else "ellipsis")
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
        t.add_column("achievement", ratio=3, no_wrap=True, overflow="crop" if theme.ASCII_MODE else "ellipsis")
        t.add_column("description", ratio=4, no_wrap=True, overflow="crop" if theme.ASCII_MODE else "ellipsis")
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
            ("this session", self.format_time(now - self.session_started)),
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
            ("rare blocks", f"{st.rare_blocks:,}"),
            ("artifacts", f"{st.artifacts_found:,}"),
            ("ore types", f"{len(st.found_ore_types)}/{len(ORES)}"),
            ("max depth", f"{st.max_depth:,.0f}m"),
        ])
        power = kv_table([
            ("hash power", f"{self.format_power(st.hash_power)} H/s"),
            ("efficiency", f"{st.efficiency:.2f}x"),
            ("ore value", f"{st.calculate_value_mult():.2f}x"),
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

    # ── Settings ──
    def render_settings_screen(self):
        settings = self.state.settings
        interval = settings.get("autosave_interval", 30)
        rows = [
            ("Theme", THEME_LABELS.get(settings.get("theme"), "Tokyo Night"), "Enter changes the palette"),
            ("ASCII glyphs", "On" if theme.ASCII_MODE else "Off", "Enter toggles Unicode/ASCII"),
            ("Autosave", "Off" if interval == 0 else f"Every {interval}s", "Off, 10s, 30s, 60s, or 5m"),
        ]
        table = Table(box=None, expand=True, padding=(0, 1), header_style=f"bold {P['dim']}")
        table.add_column("setting", ratio=2, no_wrap=True)
        table.add_column("value", ratio=2, no_wrap=True)
        table.add_column("action", ratio=4, no_wrap=True)
        for index, (name, value, description) in enumerate(rows):
            selected = index == self.selected_index
            style = Style(bgcolor=P["sel"]) if selected else None
            table.add_row(
                Text(f"{glyph('▸', '>') if selected else ' '} {name}", f"bold {P['cyan']}" if selected else P["text"]),
                Text(value, f"bold {P['yellow']}"),
                Text(description, P["dim"]),
                style=style,
            )
        note = Text("Changes apply immediately and are stored with your save. S saves now.", P["dim"])
        return card(Group(table, Text(""), note), "Settings", P["cyan"])

    # ── Offline progress ──
    def render_offline_summary_screen(self):
        summary = self.offline_summary or {}
        compact = self.console.size.width < 60 or self.console.size.height < 20

        def draw(w, h):
            elapsed = summary.get("elapsed", summary.get("seconds", 0))
            seconds = summary.get("seconds", 0)
            artifacts = sum(summary.get("artifacts", {}).values())
            rare = summary.get("rare_blocks", 0)

            def line(label, value, color=None):
                return Text(f"{label:<11}{value}", style=color or P["text"], no_wrap=True,
                            overflow="crop" if theme.ASCII_MODE else "ellipsis")

            out = [Text("Your auto-miners kept working.", f"bold {P['cyan']}", no_wrap=True)]
            if h >= 10:
                out.append(Text(""))
            out.append(line("Time away", self.format_time(elapsed), P["yellow"]))
            if elapsed > seconds + 1:
                out.append(line("Simulated", self.format_time(seconds) + " (cap)", P["dim"]))
            out.extend([
                line("Blocks", self.format_number(summary.get("blocks", 0))),
                line("Credits", "$" + self.format_number(summary.get("value", 0)), P["green"]),
                line("Depth", f"+{summary.get('depth', 0):,.2f}m", P["cyan"]),
            ])
            if h >= 10:
                out.extend([
                    line("Rare blocks", self.format_number(rare), P["yellow"]),
                    line("Artifacts", self.format_number(artifacts), P["purple"]),
                ])
            else:
                out.append(line("Rare / finds", f"{self.format_number(rare)} / {self.format_number(artifacts)}", P["yellow"]))
            if h >= 14 and summary.get("artifacts"):
                out.append(Text(""))
                for key, amount in summary["artifacts"].items():
                    out.append(line(ARTIFACTS[key]["name"], f"x{amount}", P["purple"]))
            if h >= 18 and summary.get("ores"):
                out.extend([Text(""), Text("Ore haul", f"bold {P['cyan']}")])
                for key, amount in summary["ores"].items():
                    out.append(line(ORES[key]["name"], self.format_number(amount), ORES[key]["color"]))
            return out[:h]

        root = Layout()
        root.split_column(
            Layout(self.render_header(compact=True), size=1) if compact else Layout(self.render_header(), size=3),
            Layout(card(Dyn(draw), "Welcome Back", P["green"]), name="body"),
            Layout(Align.center(Text("Press any key to continue", f"bold {P['yellow']}")), size=1),
        )
        return root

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
