# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Prestige: gating, point gain, and run reset."""

import time

from ..config import ARTIFACTS, CONFIG, ORES, UPGRADES


class PrestigeMixin:
    """Prestige reset semantics. Mixed into GameState."""

    def can_prestige(self) -> bool:
        return self.max_depth >= CONFIG["prestige_depth"]

    def prestige_gain(self) -> int:
        depth_points = int(self.max_depth / CONFIG["prestige_depth_pp"])
        credit_points = min(CONFIG["prestige_credit_cap"], int(self.run_credits / CONFIG["prestige_credit_pp"]))
        return max(1, depth_points + credit_points)

    def do_prestige(self):
        gained = self.prestige_gain()
        self.prestige_points += gained
        self.prestige_level += 1
        self.total_prestiges += 1

        # Reset but keep prestige upgrades
        self.credits = 0
        self.run_credits = 0
        self.depth = 0
        self.max_depth = 0
        self.hash_power = 1.0
        self.efficiency = 1.0
        self.rare_chance = 0.01
        self.upgrades = dict.fromkeys(UPGRADES, 0)
        self.ores = dict.fromkeys(ORES, 0)
        self.artifacts = dict.fromkeys(ARTIFACTS, 0)
        self.auto_mine_rate = 0.0
        self.auto_block_remainder = 0.0
        self.session_start = time.time()

        # Apply void walker
        vw = self.prestige_upgrades.get("void_walker", 0)
        if vw > 0:
            self.depth = vw * 100
            self.max_depth = self.depth
        self.recalculate()

        return gained
