# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Mining production: block results, ore yield, depth, artifacts, offline batches."""

import math
import random
from typing import Any, Dict, List, Tuple

from ..config import ARTIFACTS, CONFIG, ORES


class ProductionMixin:
    """Mining, auto-mining, and offline accumulation. Mixed into GameState."""

    def _ore_weights(self, depth: float) -> List[Tuple[str, float]]:
        rarity = {"common": 100, "uncommon": 30, "rare": 10, "epic": 3, "legendary": 1, "mythic": 0.2, "exotic": 0.05}
        void_mult = 5 ** self.upgrades.get("void_reactor", 0)
        void_mult *= 1 + min(self.artifacts.get("void_crystal", 0), CONFIG["artifact_max_stacks"]) * CONFIG["artifact_effects"]["void_crystal"]
        weighted = []
        for key, ore in ORES.items():
            if ore["depth"] > depth:
                continue
            depth_factor = max(1.0, (depth - ore["depth"]) / 100 + 1)
            weight = rarity[ore["rarity"]] * depth_factor
            if ORES[key]["depth"] >= ORES["void"]["depth"]:
                weight *= void_mult
            weighted.append((key, weight))
        return weighted or [("neuralite", 1.0)]

    def get_ore_at_depth(self, depth: float, rng=None) -> str:
        rng = rng or random
        weighted = self._ore_weights(depth)
        return rng.choices([k for k, _ in weighted], weights=[w for _, w in weighted])[0]

    @staticmethod
    def _empty_result() -> Dict[str, Any]:
        return {"blocks": 0, "ores": {}, "value": 0.0, "depth": 0.0,
                "artifacts": {}, "rare_blocks": 0, "seconds": 0.0}

    @staticmethod
    def _merge_result(total: Dict[str, Any], part: Dict[str, Any]) -> None:
        for key in ("blocks", "value", "depth", "rare_blocks"):
            total[key] += part[key]
        for key in ("ores", "artifacts"):
            for item, amount in part[key].items():
                total[key][item] = total[key].get(item, 0) + amount

    @staticmethod
    def _finish_result(result: Dict[str, Any]) -> Dict[str, Any]:
        result["ore"] = max(result["ores"], key=result["ores"].get) if result["ores"] else "neuralite"
        result["amount"] = sum(result["ores"].values())
        result["artifact"] = next(iter(result["artifacts"]), None)
        result["rare"] = result["rare_blocks"] > 0
        return result

    def _mine_batch(self, count: int, rng) -> Dict[str, Any]:
        result = self._empty_result()
        result["blocks"] = count
        variance = CONFIG["yield_variance"]
        depth_value = 1 + max(0.0, self.depth) / CONFIG["value_depth_scale"]

        def add_ore(ore: str, blocks: int, multiplier: float) -> None:
            if not blocks:
                return
            expected = blocks * self.efficiency * multiplier * rng.uniform(1 - variance, 1 + variance)
            amount = self.expected_roll(expected, rng, minimum=blocks)
            value = amount * ORES[ore]["base_value"] * depth_value * self.calculate_value_mult()
            result["ores"][ore] = result["ores"].get(ore, 0) + amount
            result["value"] += value
            self.ores[ore] = self.ores.get(ore, 0) + amount
            self.credits += value
            self.lifetime_credits += value
            self.run_credits += value
            self.found_ore_types.add(ore)

        base_counts = self._multinomial(count, self._ore_weights(self.depth), rng)
        for base_ore, blocks in base_counts.items():
            rare = self._binomial(blocks, self.rare_chance, rng)
            normal = blocks - rare
            result["rare_blocks"] += rare
            self.rare_blocks += rare
            add_ore(base_ore, normal, 1.0)
            better = [k for k, v in ORES.items()
                      if v["depth"] > ORES[base_ore]["depth"] and v["depth"] <= self.depth + 50]
            if better:
                for ore, rare_blocks in self._multinomial(rare, [(k, 1.0) for k in better], rng).items():
                    add_ore(ore, rare_blocks, 2.0)
            else:
                add_ore(base_ore, rare, 1.0)

        artifact_chance = min(CONFIG["artifact_max_chance"], CONFIG["artifact_base_chance"]
                              * (1 + max(0.0, self.depth) / CONFIG["artifact_depth_scale"]))
        available_artifacts = [k for k in ARTIFACTS if self.artifacts.get(k, 0) < CONFIG["artifact_max_stacks"]]
        capacity = sum(CONFIG["artifact_max_stacks"] - self.artifacts.get(k, 0) for k in available_artifacts)
        found = min(self._binomial(count, artifact_chance, rng), capacity)
        for _ in range(found):
            available_artifacts = [k for k in available_artifacts if self.artifacts.get(k, 0) < CONFIG["artifact_max_stacks"]]
            artifact = rng.choice(available_artifacts)
            result["artifacts"][artifact] = result["artifacts"].get(artifact, 0) + 1
            self.artifacts[artifact] = self.artifacts.get(artifact, 0) + 1
        self.artifacts_found += found
        self.blocks_mined += count

        low, high = CONFIG["depth_per_block"]
        depth_gain = count * rng.uniform(low, high) * self.calculate_depth_bonus()
        depth_gain /= 1 + max(0.0, self.depth) / CONFIG["depth_slowdown"]
        self.depth += depth_gain
        self.max_depth = max(self.max_depth, self.depth)
        result["depth"] = depth_gain
        if found:
            self.recalculate()
        return result

    def mine_blocks(self, count: int, rng=None) -> Dict[str, Any]:
        """Mine actual ore/depth/artifacts; large offline batches use exact-count sampling."""
        rng = rng or random
        total = self._empty_result()
        remaining = max(0, int(count))
        low, high = CONFIG["depth_per_block"]
        while remaining:
            deeper = [ore["depth"] for ore in ORES.values() if ore["depth"] > self.depth]
            average_gain = (low + high) / 2 * self.calculate_depth_bonus()
            average_gain /= 1 + max(0.0, self.depth) / CONFIG["depth_slowdown"]
            to_layer = max(1, math.ceil((min(deeper) - self.depth) / average_gain)) if deeper else CONFIG["batch_size"]
            batch = min(remaining, CONFIG["batch_size"], to_layer)
            self._merge_result(total, self._mine_batch(batch, rng))
            remaining -= batch
        return self._finish_result(total)

    def mine_block(self, rng=None) -> Dict[str, Any]:
        return self.mine_blocks(1, rng)

    def mine_manual(self, rng=None) -> Dict[str, Any]:
        """Hash power is real throughput: fractional speed yields probabilistic extra blocks."""
        rng = rng or random
        return self.mine_blocks(self.expected_roll(self.hash_power, rng, minimum=1), rng)

    def advance_auto(self, seconds: float, offline: bool = False, rng=None) -> Dict[str, Any]:
        """Advance real automatic production, retaining sub-block progress between ticks."""
        rng = rng or random
        seconds = max(0.0, seconds)
        if not seconds or self.auto_mine_rate <= 0:
            return self._finish_result(self._empty_result())
        multiplier = 1.0
        if offline:
            multiplier *= 1 + min(self.artifacts.get("temporal_gear", 0), CONFIG["artifact_max_stacks"]) * CONFIG["artifact_effects"]["temporal_gear"]
            if self.prestige_upgrades.get("time_dilation", 0):
                multiplier *= CONFIG["offline_dilation_mult"]
            self.offline_progress = seconds
        exact = seconds * self.auto_mine_rate * multiplier + self.auto_block_remainder
        blocks = int(exact)
        self.auto_block_remainder = exact - blocks
        result = self.mine_blocks(blocks, rng)
        result["seconds"] = seconds
        return result
