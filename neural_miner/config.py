# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""All balance, offline, and save tunables for Neural Miner.

Rendering never mutates these values.
"""

# ─── Game Data ───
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
                         "void_crystal": 0.25, "temporal_gear": 0.10,
                         "resonant_geode": 0.15},
    "upgrade_costs": {
        "drill_power": (15, 1.38), "drill_efficiency": (40, 1.50),
        "cooling": (100, 1.55), "scanner": (150, 1.65),
        "auto_mine": (400, 1.80), "quantum_core": (250_000, 2.80),
        "void_reactor": (60_000, 3.50), "value_amplifier": (2_500, 1.62),
        "overclock": (25_000, 2.20),
    },
    "prestige_costs": {"neural_link": 1, "quantum_entanglement": 3,
                       "void_walker": 5, "time_dilation": 10, "momentum": 8},
    "achievement_rewards": {"first_ore": 50, "depth_100": 300, "depth_1000": 5000,
                            "millionaire": 10_000, "first_prestige": 1000,
                            "all_ores": 10_000, "max_drill": 5000,
                            "trench": 50_000, "relic_hunter": 25_000,
                            "cycle_master": 100_000, "billionaire": 250_000},
    "ores": {
        "neuralite": {"name": "Neuralite", "base_value": 1, "color": "#00ffff", "rarity": "common", "depth": 0},
        "quantum": {"name": "Quantum Crystal", "base_value": 6, "color": "#ff00ff", "rarity": "uncommon", "depth": 25},
        "void": {"name": "Void Essence", "base_value": 35, "color": "#8800ff", "rarity": "rare", "depth": 200},
        "temporal": {"name": "Temporal Shard", "base_value": 180, "color": "#ff6600", "rarity": "epic", "depth": 500},
        "asymptotic": {"name": "Asymptotic Core", "base_value": 900, "color": "#ffff00", "rarity": "legendary", "depth": 1000},
        "singularity": {"name": "Singularity Fragment", "base_value": 5000, "color": "#ff0088", "rarity": "mythic", "depth": 2500},
        "omega": {"name": "Omega Lattice", "base_value": 30_000, "color": "#00ff88", "rarity": "exotic", "depth": 5000},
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
    "value_amplifier": {"name": "Value Amplifier", "base_cost": CONFIG["upgrade_costs"]["value_amplifier"][0], "cost_mult": CONFIG["upgrade_costs"]["value_amplifier"][1], "max_level": 20, "effect": "ore_value", "desc": "+15% ore value per level"},
    "overclock": {"name": "Overclock Module", "base_cost": CONFIG["upgrade_costs"]["overclock"][0], "cost_mult": CONFIG["upgrade_costs"]["overclock"][1], "max_level": 15, "effect": "auto_mult", "desc": "+25% auto-miner speed per level"},
}

PRESTIGE_UPGRADES = {
    "neural_link": {"name": "Neural Link", "cost": CONFIG["prestige_costs"]["neural_link"], "max": 10, "desc": "+10% global speed per level"},
    "quantum_entanglement": {"name": "Quantum Entanglement", "cost": CONFIG["prestige_costs"]["quantum_entanglement"], "max": 5, "desc": "+25% rare ore chance"},
    "void_walker": {"name": "Void Walker", "cost": CONFIG["prestige_costs"]["void_walker"], "max": 3, "desc": "Start 100m deeper per level"},
    "time_dilation": {"name": "Time Dilation", "cost": CONFIG["prestige_costs"]["time_dilation"], "max": 1, "desc": "Offline progress x2"},
    "momentum": {"name": "Momentum", "cost": CONFIG["prestige_costs"]["momentum"], "max": 5, "desc": "+20% depth progress per level"},
}

ACHIEVEMENTS = {
    "first_ore": {"name": "First Strike", "desc": "Mine your first ore", "reward": CONFIG["achievement_rewards"]["first_ore"]},
    "depth_100": {"name": "Deep Diver", "desc": "Reach depth 100", "reward": CONFIG["achievement_rewards"]["depth_100"]},
    "depth_1000": {"name": "Abyssal Explorer", "desc": "Reach depth 1,000", "reward": CONFIG["achievement_rewards"]["depth_1000"]},
    "millionaire": {"name": "Neural Millionaire", "desc": "Accumulate 1M credits", "reward": CONFIG["achievement_rewards"]["millionaire"]},
    "first_prestige": {"name": "Transcendence", "desc": "Prestige for the first time", "reward": CONFIG["achievement_rewards"]["first_prestige"]},
    "all_ores": {"name": "Collector", "desc": "Find every ore type", "reward": CONFIG["achievement_rewards"]["all_ores"]},
    "max_drill": {"name": "Master Miner", "desc": "Max drill power", "reward": CONFIG["achievement_rewards"]["max_drill"]},
    "trench": {"name": "Trench Walker", "desc": "Reach depth 5,000", "reward": CONFIG["achievement_rewards"]["trench"]},
    "relic_hunter": {"name": "Relic Hunter", "desc": "Find 25 artifacts in total", "reward": CONFIG["achievement_rewards"]["relic_hunter"]},
    "cycle_master": {"name": "Cycle Master", "desc": "Prestige 5 times", "reward": CONFIG["achievement_rewards"]["cycle_master"]},
    "billionaire": {"name": "Credit Singularity", "desc": "Accumulate 1B lifetime credits", "reward": CONFIG["achievement_rewards"]["billionaire"]},
}

ARTIFACTS = {
    "ancient_chip": {"name": "Ancient Chip", "desc": "+5% mining speed each (max 10)"},
    "quantum_core_fragment": {"name": "Core Fragment", "desc": "+10% ore yield each (max 10)"},
    "void_crystal": {"name": "Void Crystal", "desc": "+25% void+ ore weight each (max 10)"},
    "temporal_gear": {"name": "Temporal Gear", "desc": "+10% offline speed each (max 10)"},
    "resonant_geode": {"name": "Resonant Geode", "desc": "+15% depth progress each (max 10)"},
}
