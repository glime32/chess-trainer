<p align="center"><img src="docs/banner-chess-trainer.png" alt="chess-trainer" width="100%"></p>

<p align="center"><img src="https://img.shields.io/badge/platform-Linux%20·%20Windows-000000?style=flat-square" alt="platform"> <img src="https://img.shields.io/badge/python-3-3776ab?style=flat-square" alt="python"> <img src="https://img.shields.io/badge/license-MIT-610089?style=flat-square" alt="license"></p>

<p align="center"><a href="README.fr.md">🇫🇷 Version française</a></p>

**A small always-on-top window that analyses the chess position you just copied (FEN or PGN) with Stockfish: the 3 best moves as arrows, with their evaluation and line.**

Handy to review your games, study an opening or check a puzzle without leaving the page you're reading.

<p align="center"><img src="docs/chess-trainer.png" width="820" alt="chess-trainer"></p>

## Use

**Download:** [latest release](https://github.com/glime32/chess-trainer/releases/latest), ready to use.

1. Copy a FEN or a PGN (from lichess, chess.com, a PDF…).
2. Press your shortcut: the window opens on the position. Pressing it again hides or shows it (the running instance is reused through a local socket, no second engine).
3. Keys: **R** or **Ctrl+V** re-reads the clipboard, **F** flips the board, **Esc** hides, **Q** quits. Drag the window to move it (works on Wayland).

### Review the positions you missed

1. **A** saves the position on screen once the analysis is done. It comes back the next day.
2. When the window opens, it tells you how many positions are due. **E** shows one without arrows: click the piece, then its square.
3. Found: it comes back after 3 days, then 7, then it is learned. Missed: back to 1 day. A move almost as good as the best one (within 0.30 pawn) counts as found.

Positions stay on your computer, in `~/.local/share/chess-trainer/a-revoir.json`. The interface is in French.

The board is shown from the side to move. Settings at the top of `trainer.py`: thinking time (`THINK`, 1.5 s), number of lines (`LINES`), board size and colors, review days (`DAYS`). Tests, with no screen or Stockfish: `python3 test_trainer.py`.

## Install

### Windows 10 or 11

Download `chess-trainer-…-windows-x86_64.zip` from the latest release, unzip it and run `chess-trainer.exe`: Python, Qt and Stockfish are inside. For the shortcut, right-click `chess-trainer.exe` → *Create shortcut*, put it on the desktop, then set *Properties → Shortcut key*.

### Linux

Easiest: download `chess-trainer-…-x86_64.AppImage` from the latest release, run `chmod +x` on it, then start it. Python, Qt and Stockfish are inside (needs glibc 2.34: Ubuntu 22.04, Debian 12, Fedora 35 or newer).

From source instead: install Stockfish, PyQt6 (with its SVG part) and python-chess from your distribution:

```bash
sudo pacman -S --needed stockfish python-pyqt6 qt6-svg python-chess                        # Arch / CachyOS
sudo apt install stockfish python3-pyqt6 python3-pyqt6.qtsvg python3-chess                 # Debian / Ubuntu
sudo dnf install stockfish python3-pyqt6 python3-chess                                     # Fedora
```

Then get the code and install it:

```bash
git clone https://github.com/glime32/chess-trainer
cd chess-trainer
sudo make install
```

Bind `chess-trainer` to a keyboard shortcut (KDE: *System Settings → Shortcuts → Add New → Command*). Wayland does not let a window keep itself on top: if it gets covered, turn on *Keep above others* for it in your window manager.

> [!IMPORTANT]
> For analysis and training only. Using an engine during a live game is cheating, and chess sites ban accounts for it.
