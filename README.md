[README.md](https://github.com/user-attachments/files/29623323/README.md)
# 🧱 Tetris

A fully playable Tetris clone built in Python with [pygame](https://www.pygame.org/).

Includes the mechanics you'd expect from a real Tetris implementation, not just a bare-bones version:

- **7-bag randomizer** — every piece appears once before the bag reshuffles, so you never get unlucky droughts
- **Wall kicks** — rotations near walls/other pieces nudge the piece into a valid spot instead of failing outright
- **Ghost piece** — outline showing exactly where the current piece will land
- **Hold** — swap the active piece out for later
- **Next piece preview**
- **Soft drop & hard drop**
- **Scoring & leveling** — clearing lines increases your level, which speeds up gravity
- **Pause / Game Over / Restart** flow

## Preview

*(add a screenshot or GIF of your game here once you've run it — drag an image into this README on GitHub and it'll embed automatically)*

## How to run

```bash
pip install pygame
python tetris.py
```

Requires Python 3.8+.

## Controls

| Key         | Action              |
|-------------|---------------------|
| ← / →       | Move piece          |
| ↓           | Soft drop           |
| ↑ or X      | Rotate clockwise    |
| Z           | Rotate counter-clockwise |
| Space       | Hard drop           |
| C           | Hold piece           |
| P           | Pause               |
| R           | Restart (after game over) |
| Esc         | Quit                |

## How it works

- The board is a 10×20 grid stored as a 2D list; each cell is either empty or holds a piece-color key.
- Each of the 7 tetromino shapes (I, O, T, S, Z, J, L) is defined as 4 rotation states of (row, col) offsets.
- Collision checks validate a piece's cells against the board bounds and existing locked cells before allowing a move or rotation.
- When a piece can't move down further, it locks into the board, completed rows are cleared, and a new piece spawns from the 7-bag.
- Gravity speed decreases (game speeds up) as the level increases, which is tied to total lines cleared.

## Possible next steps

- Full SRS (Super Rotation System) kick tables for more precise T-spins
- Sound effects and background music
- DAS/ARR tuning for competitive-feel movement
- High score persistence

## License

Free to use, modify, and learn from.
