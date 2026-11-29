# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""The mine shaft renderer."""

import time

from rich.text import Text

from ..config import ORES
from . import theme
from .theme import ASCII_GLYPHS, P, mix


class ShaftMixin:
    """Mine-shaft drawing. Mixed into MinerGame."""

    # ─── Screens ───
    def _layer_at(self, d: int) -> str:
        best = "neuralite"
        for k, v in ORES.items():
            if v["depth"] <= d:
                best = k
        return best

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
                        t.append(run.translate(ASCII_GLYPHS) if theme.ASCII_MODE else run, cur)
                    run, cur = ch, sty
                else:
                    run += ch
            if run:
                t.append(run.translate(ASCII_GLYPHS) if theme.ASCII_MODE else run, cur)
            lines.append(t)
        return lines[:h]
