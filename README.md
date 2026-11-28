# Neural Miner: Depths

A terminal idle mining game built with [Rich](https://github.com/Textualize/rich).

Dig deeper, collect ore, buy upgrades, find artifacts, and prestige — all in your terminal. Pure single-player: no network, no crypto, no accounts.

## Requirements

- Python **3.9+**
- [`rich`](https://pypi.org/project/rich/) — the only runtime dependency

## Installation

Neural Miner declares `rich>=10.0` as its only runtime dependency in `pyproject.toml`, so install the project itself with `pip` rather than installing dependencies manually. The recommended approach is a virtual environment.

From the repository directory:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m neural_miner
```

Or clone first, then install:

```sh
git clone https://github.com/FALLEN-arch/neural-miner-depths.git neural-miner-depths
cd neural-miner-depths
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m neural_miner
```

> **Reactivating the virtual environment:** After closing your terminal, reactivate `.venv` before launching again:
>
> ```sh
> source .venv/bin/activate
> python -m neural_miner
> ```

### Platform package managers

**Debian / Ubuntu**

```sh
sudo apt update
sudo apt install python3 python3-pip python3-venv git
git clone https://github.com/FALLEN-arch/neural-miner-depths.git neural-miner-depths
cd neural-miner-depths
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m neural_miner
```

**Arch Linux**

```sh
sudo pacman -S python python-pip git
git clone https://github.com/FALLEN-arch/neural-miner-depths.git neural-miner-depths
cd neural-miner-depths
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m neural_miner
```

**Fedora**

```sh
sudo dnf install python3 python3-pip git
git clone https://github.com/FALLEN-arch/neural-miner-depths.git neural-miner-depths
cd neural-miner-depths
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m neural_miner
```

**macOS** (Homebrew)

```sh
brew install python git
git clone https://github.com/FALLEN-arch/neural-miner-depths.git neural-miner-depths
cd neural-miner-depths
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m neural_miner
```

**Termux** (Android)

```sh
pkg update
pkg install python git
git clone https://github.com/FALLEN-arch/neural-miner-depths.git neural-miner-depths
cd neural-miner-depths
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m neural_miner
```

## Run

```sh
python -m neural_miner       # package module form
python -m neural_miner.cli   # CLI entry point
neural-miner                  # installed script (after `pip install -e .`)
```

### Options

| Flag | Effect |
|------|--------|
| `--ascii` | Force ASCII-only glyphs (also `NEURAL_MINER_ASCII=1`) |
| `--reset` | Start fresh; old save kept as `.backup-<ts>` |
| `--help` | Show usage |

Color is auto-detected from your terminal. Set `NO_COLOR` to disable color.

## Controls

| Key | Action |
|-----|--------|
| `1`–`6` | Jump to Mine / Upgrades / Prestige / Achievements / Stats / Settings |
| `Tab` / `Shift-Tab` | Next / previous screen |
| `Space` | Mine manually (Mine screen) |
| `↑` `↓` | Move selection |
| `Enter` / `→` | Buy / activate / change setting |
| `←` | Adjust setting back |
| `q` | Quit (autosaves) |

## Save

Progress is stored at `~/.neural_miner_save.json`. Saves are written atomically (temp file + rename) so a crash mid-write never corrupts progress. A corrupt save is moved aside to `.corrupt` and a fresh game starts. Use `--reset` to begin a new game while keeping a timestamped backup.

## Development

Run the test suite:

```sh
pip install pytest
python -m pytest tests/ -q
```

Or install dev dependencies declared in `pyproject.toml`:

```sh
pip install -e ".[dev]"
pytest
```

The package layout:

```
neural-miner-depths/
├── neural_miner/
│   ├── __init__.py        # exports version
│   ├── __main__.py        # `python -m neural_miner`
│   ├── cli.py             # CLI entry point
│   ├── config.py          # game balance & constants
│   ├── save.py            # atomic save/load
│   ├── core/
│   │   ├── __init__.py    # exports GameState
│   │   ├── state.py       # GameState dataclass
│   │   ├── economy.py     # derived stats, upgrades
│   │   ├── production.py  # mining, ore, artifacts
│   │   ├── achievements.py
│   │   └── prestige.py
│   └── tui/
│       ├── __init__.py
│       ├── game.py        # MinerGame, main loop
│       ├── input.py       # key parsing, input handling
│       ├── layout.py      # responsive layout tiers
│       ├── screens.py     # all render_* methods
│       ├── shaft.py       # mine shaft renderer
│       └── theme.py       # palette, ASCII fallback
└── tests/
    ├── conftest.py
    └── test_*.py          # pytest suite (economy, production, saves, TUI)
```

The `core/` package is dependency-free (standard library only) so the economy,
save logic, and production can be tested headlessly. The `tui/` package is the
only module that imports Rich.

## License

No `LICENSE` file is included in this repository. No license is granted;
all rights are reserved by default.
