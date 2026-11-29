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
