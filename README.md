# Queens - LinkedIn Puzzle Game

An implementation of the LinkedIn Queens puzzle game with real-time visualization using Pygame. Solve it *fast* and make your friends mad.

## Game Rules

1. Place exactly 8 queens on an 8×8 board
2. **Each colored zone must contain exactly one queen**
3. Each row must contain exactly one queen
4. Each column must contain exactly one queen
5. **Queens cannot be adjacent to each other** (no touching in any of the 8 directions: up, down, left, right, or diagonals)

## Installation

```bash
pip install pygame
```

Or using uv:
```bash
uv add pygame
```

## How to Play

```bash
python main.py
```

### Controls

- **Left Click** on a cell to place/remove a queen
- **Right Click** on a cell to mark with X (indicate no queen can be placed)
- **S** - AI Solver: Automatically solve the puzzle
- **U** or **Ctrl+Z** - Undo the previous move
- **N** - Generate a new puzzle
- **R** - Reset the current puzzle
- **ESC** - Quit the game

### Visual Feedback

- **Grid lines**: Thin gray lines show cell boundaries
- **Colored zones**: Each zone must have exactly one queen
- **Blue queens**: Valid placement (no conflicts)
- **Red queens**: Invalid placement (same row/column as another queen or multiple queens in same zone)
- **Green queens**: All queens turn green when you solve the puzzle! 🎉
- **Light gray X marks**: Automatically marked cells (forbidden by queen placement - entire row, column, and adjacent cells)
- **Dark gray X marks**: Manually marked cells where you've noted no queen can be placed
- **Thick black lines**: Zone boundaries

## Features

- Randomly generated valid puzzles with colored zones
- **AI Solver** - Press 'S' to watch an intelligent agent solve the puzzle automatically
- **Automatic marking** of forbidden cells when placing queens (entire row, column, and adjacent cells)
- **Undo functionality** to revert moves (U or Ctrl+Z)
- Manual marking system for strategic planning
- Real-time conflict detection
- Interactive gameplay
- **Victory celebration** with stats and visual effects when you complete the puzzle
- Queens turn green when puzzle is solved
- Clean visual interface with zone colors
