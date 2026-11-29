# Changelog

All notable changes to Neural Miner: Depths will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- GitHub Actions CI workflow: pytest on push and pull request across Python 3.9–3.12
- Platform support documentation: Unix terminal input, Linux/macOS/Termux supported, Windows not supported

### Changed
- `cli.py`: removed redundant `Path()` wrapper (`SAVE_PATH` is already a `pathlib.Path`)
- `docs/research/README.md`: removed placeholder date and missing `HANDOFF.md` reference

## [1.2.2]

### Changed
- Screen selection is now remembered per screen and clamped to the row count, instead of resetting to the top on every switch
- `m` mines from any screen; `space`/`enter` remain screen-local

## [1.2.1]

### Fixed
- Inventory now prices held ore with the same depth scale and ore-value multiplier as actual mining, instead of base value
- Ore-layer discovery messages are no longer buried by auto-miner log spam: the auto log is throttled to every 10s and discoveries raise a header toast
- Stats "this session" timer now measures the real app session instead of time since the last autosave
- Hash power below 1,000 shows one decimal (e.g. `pow 1.4 H/s`) so small drill bonuses are visible

## [1.2.0]

### Added
- New ore layer: Omega Lattice (exotic rarity) from 5,000m depth
- Two new upgrades: Value Amplifier (+15% ore value per level) and Overclock Module (+25% auto-miner speed per level)
- New prestige upgrade: Momentum (+20% depth progress per level)
- New artifact: Resonant Geode (+15% depth progress each, max 10)
- Four new achievements: Trench Walker (5,000m), Relic Hunter (25 artifacts), Cycle Master (5 prestiges), Credit Singularity (1B lifetime credits)
- Rare blocks mined are now tracked and shown on the Stats screen
- Ore value multiplier shown on the Stats screen
- Ore-layer discovery log messages when crossing each ore's depth threshold
- Headless balance simulator (`tools/simulate.py`) used to verify economy pacing
- Ruff lint configuration and a lint job in CI

### Fixed
- Crash when mining below 5,000m with the Omega Lattice ore configured: the ore weight table had no entry for the new "exotic" rarity

## [1.0.0]

### Added
- Terminal idle mining game: manual and automatic block production with diminishing remainders
- Upgrades (drill power, efficiency, cooling, scanner, auto-mine, quantum core, void reactor)
- Prestige system with point gain, credit cap, and permanent prestige upgrades
- Achievements with credit rewards; artifacts that boost production
- Rich-based responsive terminal UI with ASCII fallback and two themes (Tokyo Night, High Contrast)
- Atomic JSON save/load (version 3) with corrupt-file backup and recovery
- 117 pytest tests covering economy, production, offline progression, prestige, save/load, achievements, and TUI helpers
- GPL-3.0-or-later license
