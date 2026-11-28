# ⛏️ Neural Miner: Depths

A terminal idle mining game built with [Rich](https://github.com/Textualize/rich).
Dig deeper, collect ore, buy upgrades, find artifacts, and prestige — all in your
terminal. Pure single-player: no network, no crypto, no accounts.

![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue)

## Features

- **Idle & active mining** — mine manually with `Space`, or buy the Auto-Miner to
  earn while you watch (and while you're away).
- **Six ore tiers** — from common Neuralite to mythic Singularity Fragments,
  unlocked as you dig deeper.
- **Upgrades & prestige** — seven run upgrades plus four permanent prestige
  upgrades. Prestige to reset your run for lasting bonuses.
- **Artifacts** — rare drops that stack (up to 10) and boost speed, yield, ore
  weight, or offline progress.
- **Achievements & toasts** — seven achievements with credit rewards and
  non-intrusive unlock notifications.
- **Offline progress** — close the game and keep earning; a "Welcome Back"
  summary shows what you made (capped at 24 h).
- **Responsive TUI** — adapts to your terminal size, handles resize live, and
  restores your terminal cleanly on exit or crash.
- **Themes & ASCII mode** — Tokyo Night and High Contrast palettes; a pure-ASCII
  fallback for limited terminals.
- **Autosave** — atomic, versioned saves with corrupt-file recovery.

## Requirements

- Python **3.9+**
- [`rich`](https://pypi.org/project/rich/) — the only runtime dependency

## Install

Clone the repo, then install the single dependency. Pick your platform below.

### Termux (Android)

```sh
pkg update
pkg install python git
pip install rich
git clone https://github.com/FALLEN-arch/neural-miner-depths.git neural-miner-depths
cd neural-miner-depths
python -m neural_miner
```

### Debian / Ubuntu

```sh
sudo apt update
sudo apt install python3 python3-pip git
pip3 install rich          # or: sudo apt install python3-rich
git clone https://github.com/FALLEN-arch/neural-miner-depths.git neural-miner-depths
cd neural-miner-depths
python3 -m neural_miner
```

### Arch Linux

```sh
sudo pacman -S python python-pip git
pip install rich           # or: sudo pacman -S python-rich
git clone https://github.com/FALLEN-arch/neural-miner-depths.git neural-miner-depths
cd neural-miner-depths
python -m neural_miner
```

### Fedora

```sh
sudo dnf install python3 python3-pip git
pip3 install rich
git clone https://github.com/FALLEN-arch/neural-miner-depths.git neural-miner-depths
cd neural-miner-depths
python3 -m neural_miner
```

### macOS

With [Homebrew](https://brew.sh):

```sh
brew install python git
pip3 install rich
git clone https://github.com/FALLEN-arch/neural-miner-depths.git neural-miner-depths
cd neural-miner-depths
python3 -m neural_miner
```

### A virtual environment (recommended anywhere)

```sh
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install rich
python -m neural_miner
```

## Run

Any of these entry points works:

```sh
python -m neural_miner       # package module form
python -m neural_miner.cli   # CLI entry point
neural-miner                  # installed script (after pip install -e .)
```

### Options

| Flag | Effect |
|------|--------|
| `--ascii` | Force ASCII-only glyphs (also `NEURAL_MINER_ASCII=1`) |
| `--reset` | Start fresh; the old save is kept as a `.backup-<ts>` file |
| `--help`  | Show usage |

These flags work with all entry points: `python -m neural_miner`, `python -m neural_miner.cli`, or the installed `neural-miner` script.

Color is auto-detected from your terminal. Set `NO_COLOR` to disable color,
`COLORTERM=truecolor` for 24-bit color.

## Controls

| Key | Action |
|-----|--------|
| `1`–`6` | Jump to Mine / Upgrades / Prestige / Achievements / Stats / Settings |
| `Tab` / `Shift-Tab` | Next / previous screen |
| `Space` | Mine manually (on the Mine screen) |
| `↑` `↓` | Move selection |
| `Enter` / `→` | Buy / activate / change setting |
| `←` | Adjust setting back |
| `q` | Quit (autosaves) |

## Save

Progress is stored at `~/.neural_miner_save.json`. Saves are written atomically
(temp file + rename) so a crash mid-write never corrupts your progress. A corrupt
save is moved aside to `.corrupt` and a fresh game starts. Use `--reset` to begin
a new game while keeping a timestamped backup.

## Development

Run the test suite:

```sh
pip install pytest
python -m pytest tests/ -q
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
│   ├── core/              # dependency-free game core
│   │   ├── __init__.py    # exports GameState
│   │   ├── state.py       # GameState dataclass
│   │   ├── economy.py     # derived stats, upgrades
│   │   ├── production.py  # mining, ore, artifacts
│   │   ├── achievements.py
│   │   └── prestige.py
│   └── tui/               # Rich TUI (only module using Rich)
│       ├── __init__.py
│       ├── game.py        # MinerGame, main loop
│       ├── input.py       # key parsing, input handling
│       ├── layout.py      # responsive layout tiers
│       ├── screens.py     # all render_* methods
│       ├── shaft.py       # mine shaft renderer
│       └── theme.py       # palette, ASCII fallback
└── tests/                 # pytest suite (economy, production, saves, TUI)
```

The `core/` package is dependency-free (standard library only) so the economy,
save logic, and production can be tested headlessly. The `tui/` package is the
only module that imports Rich.

## License

Single-player, offline, just for fun.
