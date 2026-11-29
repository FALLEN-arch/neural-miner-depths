# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Derived-stat formulas, sampling helpers, and upgrade purchases."""

import math
import random

from ..config import CONFIG, PRESTIGE_UPGRADES, UPGRADES


class EconomyMixin:
    """Cost/yield formulas and sampling. Mixed into GameState."""

    def recalculate(self) -> None:
        self.hash_power = self.calculate_hash_power()
        self.efficiency = self.calculate_efficiency()
        self.rare_chance = self.calculate_rare_chance()
        self.auto_mine_rate = self.calculate_auto_speed()

    def calculate_hash_power(self) -> float:
        drill = 1 + self.upgrades.get("drill_power", 0) * 0.10
        quantum = 2 ** self.upgrades.get("quantum_core", 0)
        link = 1 + self.prestige_upgrades.get("neural_link", 0) * 0.10
        chips = 1 + min(self.artifacts.get("ancient_chip", 0), CONFIG["artifact_max_stacks"]) * CONFIG["artifact_effects"]["ancient_chip"]
        return drill * quantum * link * chips

    def calculate_efficiency(self) -> float:
        drill = 1 + self.upgrades.get("drill_efficiency", 0) * 0.05
        fragments = 1 + min(self.artifacts.get("quantum_core_fragment", 0), CONFIG["artifact_max_stacks"]) * CONFIG["artifact_effects"]["quantum_core_fragment"]
        return drill * fragments

    def calculate_rare_chance(self) -> float:
        chance = CONFIG["base_rare_chance"] + self.upgrades.get("scanner", 0) * CONFIG["scanner_rare_bonus"]
        chance *= 1 + self.prestige_upgrades.get("quantum_entanglement", 0) * 0.25
        return min(chance, CONFIG["max_rare_chance"])

    def calculate_auto_speed(self) -> float:
        rate = self.upgrades.get("auto_mine", 0) * CONFIG["auto_base_rate"] * self.hash_power
        return rate * (1 + self.upgrades.get("overclock", 0) * 0.25)

    def calculate_depth_bonus(self) -> float:
        bonus = 1 + self.upgrades.get("cooling", 0) * CONFIG["cooling_depth_bonus"]
        bonus *= 1 + self.prestige_upgrades.get("momentum", 0) * 0.20
        bonus *= 1 + min(self.artifacts.get("resonant_geode", 0), CONFIG["artifact_max_stacks"]) * CONFIG["artifact_effects"]["resonant_geode"]
        return bonus

    def calculate_value_mult(self) -> float:
        return 1 + self.upgrades.get("value_amplifier", 0) * 0.15

    @staticmethod
    def expected_roll(value: float, rng=None, minimum: int = 0) -> int:
        """Round fractional output without biasing its expected value."""
        rng = rng or random
        whole = int(value)
        return max(minimum, whole + int(rng.random() < value - whole))

    @staticmethod
    def _binomial(n: int, probability: float, rng) -> int:
        """Randomized batch sampling without third-party numeric libraries."""
        if n <= 0 or probability <= 0:
            return 0
        if probability >= 1:
            return n
        if n < 64:
            return sum(rng.random() < probability for _ in range(n))
        tail = min(probability, 1 - probability)
        mean = n * tail
        if mean < 10:  # Exact Poisson sampling for the rare tail.
            threshold, product, count = math.exp(-mean), 1.0, 0
            while product > threshold:
                count += 1
                product *= rng.random()
            sampled = count - 1
            return sampled if probability <= 0.5 else n - sampled
        sampled = round(rng.gauss(n * probability, math.sqrt(n * probability * (1 - probability))))
        return max(0, min(n, sampled))

    @classmethod
    def _multinomial(cls, count: int, weighted, rng):
        result, remaining, weight_left = {}, count, sum(w for _, w in weighted)
        for key, weight in weighted[:-1]:
            taken = cls._binomial(remaining, weight / weight_left if weight_left else 0, rng)
            result[key] = taken
            remaining -= taken
            weight_left -= weight
        if weighted:
            result[weighted[-1][0]] = remaining
        return result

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
        self.recalculate()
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
        self.recalculate()
        return True
