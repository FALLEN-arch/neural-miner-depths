# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Achievement unlocking and reward grants."""

from ..config import ACHIEVEMENTS, CONFIG, ORES, UPGRADES


class AchievementsMixin:
    """Achievement checks. Mixed into GameState."""

    def check_achievements(self):
        newly_unlocked = []

        if not self.achievements["first_ore"] and self.blocks_mined >= 1:
            self.achievements["first_ore"] = True
            newly_unlocked.append("first_ore")

        if not self.achievements["depth_100"] and self.max_depth >= 100:
            self.achievements["depth_100"] = True
            newly_unlocked.append("depth_100")

        if not self.achievements["depth_1000"] and self.max_depth >= CONFIG["prestige_depth"]:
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

        if not self.achievements["trench"] and self.max_depth >= 5000:
            self.achievements["trench"] = True
            newly_unlocked.append("trench")

        if not self.achievements["relic_hunter"] and self.artifacts_found >= 25:
            self.achievements["relic_hunter"] = True
            newly_unlocked.append("relic_hunter")

        if not self.achievements["cycle_master"] and self.total_prestiges >= 5:
            self.achievements["cycle_master"] = True
            newly_unlocked.append("cycle_master")

        if not self.achievements["billionaire"] and self.lifetime_credits >= 1_000_000_000:
            self.achievements["billionaire"] = True
            newly_unlocked.append("billionaire")

        # Grant rewards
        for ach in newly_unlocked:
            self.credits += ACHIEVEMENTS[ach]["reward"]

        return newly_unlocked
