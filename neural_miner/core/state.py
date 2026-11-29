# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""GameState dataclass: fields, serialization, and the combined mixins."""

import time
from dataclasses import asdict, dataclass, field, fields
from typing import Any, Dict

from ..config import (
    ACHIEVEMENTS,
    ARTIFACTS,
    CONFIG,
    ORES,
    PRESTIGE_UPGRADES,
    UPGRADES,
)
from .achievements import AchievementsMixin
from .economy import EconomyMixin
from .prestige import PrestigeMixin
from .production import ProductionMixin


@dataclass
class GameState(ProductionMixin, EconomyMixin, PrestigeMixin, AchievementsMixin):
    # Resources
    credits: float = 0
    lifetime_credits: float = 0
    run_credits: float = 0
    ores: Dict[str, int] = field(default_factory=lambda: dict.fromkeys(ORES, 0))

    # Progression
    depth: float = 0.0
    max_depth: float = 0.0
    hash_power: float = 1.0
    efficiency: float = 1.0
    rare_chance: float = 0.01

    # Upgrades
    upgrades: Dict[str, int] = field(default_factory=lambda: dict.fromkeys(UPGRADES, 0))
    prestige_upgrades: Dict[str, int] = field(default_factory=lambda: dict.fromkeys(PRESTIGE_UPGRADES, 0))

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
    achievements: Dict[str, bool] = field(default_factory=lambda: dict.fromkeys(ACHIEVEMENTS, False))
    found_ore_types: set = field(default_factory=set)
    artifacts: Dict[str, int] = field(default_factory=lambda: dict.fromkeys(ARTIFACTS, 0))

    # Interface preferences (loaded tolerantly from older saves)
    settings: Dict[str, Any] = field(default_factory=lambda: {
        "theme": "tokyo-night", "ascii": False, "autosave_interval": 30,
    })

    # Statistics
    total_clicks: int = 0
    blocks_mined: int = 0
    artifacts_found: int = 0
    rare_blocks: int = 0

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
