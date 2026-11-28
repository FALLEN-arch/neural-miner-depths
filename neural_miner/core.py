"""Pure game state, economy, production, and persistence for Neural Miner."""

import json
import math
import os
import random
import time
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SAVE_PATH = Path.home() / ".neural_miner_save.json"
VERSION = "1.0.0"

# ─── Game Data ───
# All balance, offline, and save tunables live here; rendering never mutates them.
CONFIG = {
    "save_version": 3,
    "offline_min_seconds": 60,
    "offline_cap_hours": 24,
    "auto_base_rate": 0.50,
    "batch_size": 100_000,
    "yield_variance": 0.20,
    "value_depth_scale": 1000.0,
    "depth_per_block": (0.018, 0.032),
    "depth_slowdown": 25.0,
    "cooling_depth_bonus": 0.06,
    "base_rare_chance": 0.01,
    "scanner_rare_bonus": 0.02,
    "max_rare_chance": 0.50,
    "artifact_base_chance": 0.001,
    "artifact_depth_scale": 500.0,
    "artifact_max_chance": 0.02,
    "artifact_max_stacks": 10,
    "offline_dilation_mult": 2.0,
    "prestige_depth": 1000,
    "prestige_depth_pp": 100,
    "prestige_credit_pp": 5_000_000,
    "prestige_credit_cap": 20,
    "artifact_effects": {"ancient_chip": 0.05, "quantum_core_fragment": 0.10,
                         "void_crystal": 0.25, "temporal_gear": 0.10},
    "upgrade_costs": {
        "drill_power": (15, 1.38), "drill_efficiency": (40, 1.50),
        "cooling": (100, 1.55), "scanner": (150, 1.65),
        "auto_mine": (400, 1.80), "quantum_core": (250_000, 2.80),
        "void_reactor": (60_000, 3.50),
    },
    "prestige_costs": {"neural_link": 1, "quantum_entanglement": 3,
                       "void_walker": 5, "time_dilation": 10},
    "achievement_rewards": {"first_ore": 50, "depth_100": 300, "depth_1000": 5000,
                            "millionaire": 10_000, "first_prestige": 1000,
                            "all_ores": 10_000, "max_drill": 5000},
    "ores": {
        "neuralite": {"name": "Neuralite", "base_value": 1, "color": "#00ffff", "rarity": "common", "depth": 0},
        "quantum": {"name": "Quantum Crystal", "base_value": 6, "color": "#ff00ff", "rarity": "uncommon", "depth": 25},
        "void": {"name": "Void Essence", "base_value": 35, "color": "#8800ff", "rarity": "rare", "depth": 200},
        "temporal": {"name": "Temporal Shard", "base_value": 180, "color": "#ff6600", "rarity": "epic", "depth": 500},
        "asymptotic": {"name": "Asymptotic Core", "base_value": 900, "color": "#ffff00", "rarity": "legendary", "depth": 1000},
        "singularity": {"name": "Singularity Fragment", "base_value": 5000, "color": "#ff0088", "rarity": "mythic", "depth": 2500},
    },
}
ORES = CONFIG["ores"]

UPGRADES = {
    "drill_power": {"name": "Drill Power", "base_cost": CONFIG["upgrade_costs"]["drill_power"][0], "cost_mult": CONFIG["upgrade_costs"]["drill_power"][1], "max_level": 100, "effect": "hash_power", "desc": "+10% mining speed per level"},
    "drill_efficiency": {"name": "Drill Efficiency", "base_cost": CONFIG["upgrade_costs"]["drill_efficiency"][0], "cost_mult": CONFIG["upgrade_costs"]["drill_efficiency"][1], "max_level": 50, "effect": "efficiency", "desc": "+5% ore yield per level"},
    "cooling": {"name": "Cooling System", "base_cost": CONFIG["upgrade_costs"]["cooling"][0], "cost_mult": CONFIG["upgrade_costs"]["cooling"][1], "max_level": 30, "effect": "depth_bonus", "desc": "+6% depth progress per level"},
    "scanner": {"name": "Ore Scanner", "base_cost": CONFIG["upgrade_costs"]["scanner"][0], "cost_mult": CONFIG["upgrade_costs"]["scanner"][1], "max_level": 20, "effect": "rare_find", "desc": "+2% rare ore chance per level"},
    "auto_mine": {"name": "Auto-Miner", "base_cost": CONFIG["upgrade_costs"]["auto_mine"][0], "cost_mult": CONFIG["upgrade_costs"]["auto_mine"][1], "max_level": 10, "effect": "auto_speed", "desc": "Real blocks while online/offline"},
    "quantum_core": {"name": "Quantum Core", "base_cost": CONFIG["upgrade_costs"]["quantum_core"][0], "cost_mult": CONFIG["upgrade_costs"]["quantum_core"][1], "max_level": 5, "effect": "quantum_boost", "desc": "x2 mining speed per level"},
    "void_reactor": {"name": "Void Reactor", "base_cost": CONFIG["upgrade_costs"]["void_reactor"][0], "cost_mult": CONFIG["upgrade_costs"]["void_reactor"][1], "max_level": 3, "effect": "void_boost", "desc": "x5 void+ ore weight per level"},
}

PRESTIGE_UPGRADES = {
    "neural_link": {"name": "Neural Link", "cost": CONFIG["prestige_costs"]["neural_link"], "max": 10, "desc": "+10% global speed per level"},
    "quantum_entanglement": {"name": "Quantum Entanglement", "cost": CONFIG["prestige_costs"]["quantum_entanglement"], "max": 5, "desc": "+25% rare ore chance"},
    "void_walker": {"name": "Void Walker", "cost": CONFIG["prestige_costs"]["void_walker"], "max": 3, "desc": "Start 100m deeper per level"},
    "time_dilation": {"name": "Time Dilation", "cost": CONFIG["prestige_costs"]["time_dilation"], "max": 1, "desc": "Offline progress x2"},
}

ACHIEVEMENTS = {
    "first_ore": {"name": "First Strike", "desc": "Mine your first ore", "reward": CONFIG["achievement_rewards"]["first_ore"]},
    "depth_100": {"name": "Deep Diver", "desc": "Reach depth 100", "reward": CONFIG["achievement_rewards"]["depth_100"]},
    "depth_1000": {"name": "Abyssal Explorer", "desc": "Reach depth 1,000", "reward": CONFIG["achievement_rewards"]["depth_1000"]},
    "millionaire": {"name": "Neural Millionaire", "desc": "Accumulate 1M credits", "reward": CONFIG["achievement_rewards"]["millionaire"]},
    "first_prestige": {"name": "Transcendence", "desc": "Prestige for the first time", "reward": CONFIG["achievement_rewards"]["first_prestige"]},
    "all_ores": {"name": "Collector", "desc": "Find every ore type", "reward": CONFIG["achievement_rewards"]["all_ores"]},
    "max_drill": {"name": "Master Miner", "desc": "Max drill power", "reward": CONFIG["achievement_rewards"]["max_drill"]},
}

ARTIFACTS = {
    "ancient_chip": {"name": "Ancient Chip", "desc": "+5% mining speed each (max 10)"},
    "quantum_core_fragment": {"name": "Core Fragment", "desc": "+10% ore yield each (max 10)"},
    "void_crystal": {"name": "Void Crystal", "desc": "+25% void+ ore weight each (max 10)"},
    "temporal_gear": {"name": "Temporal Gear", "desc": "+10% offline speed each (max 10)"},
}

# ─── Game State ───
@dataclass
class GameState:
    # Resources
    credits: float = 0
    lifetime_credits: float = 0
    run_credits: float = 0
    ores: Dict[str, int] = field(default_factory=lambda: {k: 0 for k in ORES})

    # Progression
    depth: float = 0.0
    max_depth: float = 0.0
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
    auto_mine_rate: float = 0.0
    auto_block_remainder: float = 0.0
    offline_progress: float = 0.0
    session_start: float = field(default_factory=time.time)
    last_save: float = field(default_factory=time.time)
    playtime: float = 0

    # Achievements
    achievements: Dict[str, bool] = field(default_factory=lambda: {k: False for k in ACHIEVEMENTS})
    found_ore_types: set = field(default_factory=set)
    artifacts: Dict[str, int] = field(default_factory=lambda: {k: 0 for k in ARTIFACTS})

    # Interface preferences (loaded tolerantly from older saves)
    settings: Dict[str, Any] = field(default_factory=lambda: {
        "theme": "tokyo-night", "ascii": False, "autosave_interval": 30,
    })

    # Statistics
    total_clicks: int = 0
    blocks_mined: int = 0
    artifacts_found: int = 0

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
        return self.upgrades.get("auto_mine", 0) * CONFIG["auto_base_rate"] * self.hash_power

    def calculate_depth_bonus(self) -> float:
        return 1 + self.upgrades.get("cooling", 0) * CONFIG["cooling_depth_bonus"]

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
    def _multinomial(cls, count: int, weighted: List[Tuple[str, float]], rng) -> Dict[str, int]:
        result, remaining, weight_left = {}, count, sum(w for _, w in weighted)
        for key, weight in weighted[:-1]:
            taken = cls._binomial(remaining, weight / weight_left if weight_left else 0, rng)
            result[key] = taken
            remaining -= taken
            weight_left -= weight
        if weighted:
            result[weighted[-1][0]] = remaining
        return result

    def _ore_weights(self, depth: float) -> List[Tuple[str, float]]:
        rarity = {"common": 100, "uncommon": 30, "rare": 10, "epic": 3, "legendary": 1, "mythic": 0.2}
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
            value = amount * ORES[ore]["base_value"] * depth_value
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
        self.upgrades = {k: 0 for k in UPGRADES}
        self.ores = {k: 0 for k in ORES}
        self.artifacts = {k: 0 for k in ARTIFACTS}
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

        # Grant rewards
        for ach in newly_unlocked:
            self.credits += ACHIEVEMENTS[ach]["reward"]

        return newly_unlocked

    def to_dict(self) -> Dict:
        data = asdict(self)
        data["found_ore_types"] = sorted(self.found_ore_types)
        data["version"] = CONFIG["save_version"]
        return data

    @classmethod
    def from_dict(cls, data: Dict) -> "GameState":
        if not isinstance(data, dict):
            raise ValueError("Save root must be an object")
        fresh = cls()
        kwargs: Dict[str, Any] = {}
        for name in ("ores", "upgrades", "prestige_upgrades", "achievements", "artifacts", "settings"):
            supplied = data.get(name, {})
            if not isinstance(supplied, dict):
                raise ValueError(f"Invalid {name} table")
            merged = getattr(fresh, name).copy()
            for key in merged:
                if key in supplied:
                    merged[key] = supplied[key]
            kwargs[name] = merged
        for item in fields(cls):
            if item.name not in kwargs and item.name != "found_ore_types" and item.name in data:
                kwargs[item.name] = data[item.name]
        kwargs["found_ore_types"] = {k for k in data.get("found_ore_types", []) if k in ORES}
        state = cls(**kwargs)
        state.recalculate()
        return state


def save_state(state: GameState, path=None, now: Optional[float] = None) -> None:
    """Atomically persist a save; a partial write never replaces a valid save."""
    path = Path(path) if path is not None else SAVE_PATH
    state.last_save = time.time() if now is None else now
    temporary = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with temporary.open("w", encoding="utf-8") as handle:
            json.dump(state.to_dict(), handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def load_state(path=None) -> Tuple[GameState, str]:
    """Load legacy/partial saves, ignore extra keys, and preserve corrupt files."""
    path = Path(path) if path is not None else SAVE_PATH
    if not path.exists():
        return GameState(), "new"
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return GameState.from_dict(data), "loaded"
    except Exception as exc:
        backup = path.with_name(path.name + ".corrupt")
        if backup.exists():
            backup = path.with_name(path.name + f".corrupt-{time.time_ns()}")
        try:
            os.replace(path, backup)
            return GameState(), f"Load failed: {exc}. Corrupt save backed up to {backup.name}"
        except OSError:
            return GameState(), f"Load failed: {exc}. Could not back up corrupt save"
