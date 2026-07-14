import random
from collections import deque
from typing import Dict, List, Set, Tuple

import pygame

# Constants
BOARD_SIZE = 8
CELL_SIZE = 70
MARGIN = 60
SCREEN_WIDTH = BOARD_SIZE * CELL_SIZE + 2 * MARGIN
SCREEN_HEIGHT = BOARD_SIZE * CELL_SIZE + 2 * MARGIN

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
LIGHT_GRAY = (220, 220, 220)
DARK_GRAY = (150, 150, 150)
VERY_LIGHT_GRAY = (190, 190, 190)
BLUE = (100, 149, 237)
GREEN = (144, 238, 144)
RED = (255, 99, 71)
GOLD = (255, 215, 0)

# Zone colors - pastel colors for better visibility
ZONE_COLORS = [
    (255, 182, 193),  # Light Pink
    (173, 216, 230),  # Light Blue
    (144, 238, 144),  # Light Green
    (255, 218, 185),  # Peach
    (221, 160, 221),  # Plum
    (255, 255, 186),  # Light Yellow
    (255, 218, 224),  # Light Coral
    (216, 191, 216),  # Thistle
]


class QueensGame:
    def __init__(self, size: int = BOARD_SIZE):
        self.size = size
        self.board: Set[Tuple[int, int]] = (
            set()
        )  # Set of (row, col) where queens are placed
        self.marks: Set[Tuple[int, int]] = (
            set()
        )  # Set of (row, col) marked with X (no queen)
        self.auto_marks: Set[Tuple[int, int]] = (
            set()
        )  # Set of auto-generated marks from queen placement
        self.solution: Set[Tuple[int, int]] = set()  # The correct solution
        self.zones: Dict[Tuple[int, int], int] = {}  # Maps (row, col) to zone_id
        self.zone_cells: Dict[int, Set[Tuple[int, int]]] = (
            {}
        )  # Maps zone_id to set of cells
        self.clues = {"top": [], "bottom": [], "left": [], "right": []}
        self.history: List[
            Tuple[Set[Tuple[int, int]], Set[Tuple[int, int]], Set[Tuple[int, int]]]
        ] = []  # History of (board, marks, auto_marks)
        self.generate_puzzle()

    def generate_zones(self):
        """Generate connected regions (zones) on the board"""
        # Initialize all cells as unassigned
        all_cells = {(r, c) for r in range(self.size) for c in range(self.size)}
        unassigned = all_cells.copy()
        self.zones = {}
        self.zone_cells = {}

        # We need exactly self.size zones (8 zones for 8x8 board)
        # Each zone should have approximately self.size cells (8 cells each)
        target_size = self.size

        for zone_id in range(self.size):
            if not unassigned:
                break

            # Start a new zone from a random unassigned cell
            start = random.choice(list(unassigned))
            current_zone = set([start])
            unassigned.remove(start)

            # Use BFS to grow the zone to target size
            frontier = deque([start])

            # Calculate how many cells should still be in remaining zones
            remaining_zones = self.size - zone_id - 1
            cells_needed_later = (
                remaining_zones * target_size if remaining_zones > 0 else 0
            )
            max_zone_size = len(unassigned) + 1 - cells_needed_later

            # Ensure we don't make the zone too big or too small
            desired_size = (
                min(target_size, max_zone_size)
                if remaining_zones > 0
                else len(unassigned) + 1
            )
            desired_size = max(1, desired_size)  # At least 1 cell

            while frontier and len(current_zone) < desired_size and unassigned:
                cell = frontier.popleft()
                r, c = cell

                # Get neighbors and shuffle for randomness
                neighbors = [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]
                random.shuffle(neighbors)

                for nr, nc in neighbors:
                    if (
                        0 <= nr < self.size
                        and 0 <= nc < self.size
                        and (nr, nc) in unassigned
                        and len(current_zone) < desired_size
                    ):
                        current_zone.add((nr, nc))
                        unassigned.remove((nr, nc))
                        frontier.append((nr, nc))

            # Assign the zone
            for cell in current_zone:
                self.zones[cell] = zone_id
            self.zone_cells[zone_id] = current_zone

        # If there are any remaining unassigned cells (shouldn't happen, but safety check)
        # Assign them to adjacent zones to maintain connectivity
        if unassigned:
            for cell in list(unassigned):
                r, c = cell
                neighbors = [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]
                random.shuffle(neighbors)

                for nr, nc in neighbors:
                    if (nr, nc) in self.zones:
                        zone = self.zones[(nr, nc)]
                        self.zones[cell] = zone
                        self.zone_cells[zone].add(cell)
                        break

    def generate_puzzle(self):
        """Generate a valid Queens puzzle with zones and a unique solution"""
        # Generate zones first
        self.generate_zones()
        # Generate a random valid solution that respects zones
        self.solution = self.generate_random_solution()

    def generate_random_solution(self) -> Set[Tuple[int, int]]:
        """Generate a random valid queen placement respecting zones"""
        solution = set()
        zones_filled = set()

        def is_safe(row: int, col: int) -> bool:
            zone = self.zones[(row, col)]
            # Check if zone already has a queen
            if zone in zones_filled:
                return False
            # Check row and column conflicts
            for r, c in solution:
                if r == row or c == col:
                    return False
                # Check if adjacent (8 directions)
                if abs(r - row) <= 1 and abs(c - col) <= 1:
                    return False
            return True

        def place_queens(zone_id: int) -> bool:
            if zone_id >= len(self.zone_cells):
                return len(solution) == self.size

            # Get all cells in this zone
            zone_positions = list(self.zone_cells[zone_id])
            random.shuffle(zone_positions)

            for row, col in zone_positions:
                if is_safe(row, col):
                    solution.add((row, col))
                    zones_filled.add(zone_id)
                    if place_queens(zone_id + 1):
                        return True
                    solution.remove((row, col))
                    zones_filled.remove(zone_id)

            return False

        place_queens(0)
        return solution

    def toggle_queen(self, row: int, col: int):
        """Toggle a queen at the given position"""
        # Save current state to history
        self.history.append(
            (self.board.copy(), self.marks.copy(), self.auto_marks.copy())
        )

        if (row, col) in self.board:
            # Removing queen - clear all auto marks and regenerate from remaining queens
            self.board.remove((row, col))
            self.auto_marks.clear()
            for qr, qc in self.board:
                self._add_auto_marks(qr, qc)
        else:
            # Placing queen
            # Remove any marks at this position
            if (row, col) in self.marks:
                self.marks.remove((row, col))
            if (row, col) in self.auto_marks:
                self.auto_marks.remove((row, col))

            self.board.add((row, col))
            self._add_auto_marks(row, col)

    def _add_auto_marks(self, row: int, col: int):
        """Add automatic marks for forbidden cells based on queen placement"""
        # Mark entire row
        for c in range(self.size):
            if (row, c) not in self.board:
                self.auto_marks.add((row, c))

        # Mark entire column
        for r in range(self.size):
            if (r, col) not in self.board:
                self.auto_marks.add((r, col))

        # Mark all adjacent cells (8 directions)
        directions = [
            (-1, -1),
            (-1, 0),
            (-1, 1),
            (0, -1),
            (0, 1),
            (1, -1),
            (1, 0),
            (1, 1),
        ]
        for dr, dc in directions:
            nr, nc = row + dr, col + dc
            if (
                0 <= nr < self.size
                and 0 <= nc < self.size
                and (nr, nc) not in self.board
            ):
                self.auto_marks.add((nr, nc))

    def undo(self):
        """Undo the last move"""
        if self.history:
            self.board, self.marks, self.auto_marks = self.history.pop()

    def toggle_mark(self, row: int, col: int):
        """Toggle an X mark at the given position"""
        # Don't mark if there's a queen or auto-mark
        if (row, col) in self.board or (row, col) in self.auto_marks:
            return

        # Save state for undo
        self.history.append(
            (self.board.copy(), self.marks.copy(), self.auto_marks.copy())
        )

        if (row, col) in self.marks:
            self.marks.remove((row, col))
        else:
            self.marks.add((row, col))

    def is_valid_placement(self) -> bool:
        """Check if current placement is valid (no conflicts)"""
        queens = list(self.board)
        zone_counts = {}

        for row, col in queens:
            zone = self.zones[(row, col)]
            zone_counts[zone] = zone_counts.get(zone, 0) + 1

        # Check if any zone has more than one queen
        if any(count > 1 for count in zone_counts.values()):
            return False

        # Check row and column conflicts
        for i in range(len(queens)):
            for j in range(i + 1, len(queens)):
                r1, c1 = queens[i]
                r2, c2 = queens[j]
                if r1 == r2 or c1 == c2:
                    return False
                # Check if adjacent (8 directions)
                if abs(r1 - r2) <= 1 and abs(c1 - c2) <= 1:
                    return False
        return True

    def is_solved(self) -> bool:
        """Check if the puzzle is solved correctly"""
        if len(self.board) != self.size:
            return False

        # Check if each zone has exactly one queen
        zone_counts = {}
        for row, col in self.board:
            zone = self.zones[(row, col)]
            zone_counts[zone] = zone_counts.get(zone, 0) + 1

        if len(zone_counts) != self.size or any(
            count != 1 for count in zone_counts.values()
        ):
            return False

        return self.board == self.solution

    def get_conflicts(self) -> Set[Tuple[int, int]]:
        """Get all queen positions that are in conflict"""
        conflicts = set()
        queens = list(self.board)

        # Check zone conflicts
        zone_queens = {}
        for row, col in queens:
            zone = self.zones[(row, col)]
            if zone not in zone_queens:
                zone_queens[zone] = []
            zone_queens[zone].append((row, col))

        for zone, positions in zone_queens.items():
            if len(positions) > 1:
                conflicts.update(positions)

        # Check row and column conflicts
        for i in range(len(queens)):
            for j in range(i + 1, len(queens)):
                r1, c1 = queens[i]
                r2, c2 = queens[j]
                if r1 == r2 or c1 == c2:
                    conflicts.add((r1, c1))
                    conflicts.add((r2, c2))
                # Check if adjacent (8 directions)
                if abs(r1 - r2) <= 1 and abs(c1 - c2) <= 1:
                    conflicts.add((r1, c1))
                    conflicts.add((r2, c2))
        return conflicts

    def solve_puzzle(self) -> bool:
        """Solve the puzzle using backtracking algorithm"""
        # Clear current board
        self.board.clear()
        self.auto_marks.clear()

        def is_valid_position(row: int, col: int) -> bool:
            """Check if placing a queen at (row, col) is valid"""
            zone = self.zones[(row, col)]

            # Check zone constraint - ensure zone doesn't have a queen already
            for r, c in self.board:
                if self.zones[(r, c)] == zone:
                    return False

            # Check row and column constraints
            for r, c in self.board:
                if r == row or c == col:
                    return False
                # Check adjacency constraint (no touching)
                if abs(r - row) <= 1 and abs(c - col) <= 1:
                    return False

            return True

        def backtrack(zone_id: int) -> bool:
            """Recursively place queens zone by zone"""
            if zone_id >= len(self.zone_cells):
                return len(self.board) == self.size

            # Try each cell in this zone
            zone_positions = list(self.zone_cells[zone_id])

            for row, col in zone_positions:
                if is_valid_position(row, col):
                    self.board.add((row, col))
                    self._add_auto_marks(row, col)

                    if backtrack(zone_id + 1):
                        return True

                    # Backtrack
                    self.board.remove((row, col))
                    # Rebuild auto marks from remaining queens
                    self.auto_marks.clear()
                    for qr, qc in self.board:
                        self._add_auto_marks(qr, qc)

            return False

        # Start solving
        success = backtrack(0)
        return success


class QueensVisualizer:
    def __init__(self, game: QueensGame):
        pygame.init()
        self.game = game
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Queens - LinkedIn Game")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        self.game_won = False
        self.solver_running = False
        self.solver_step_delay = 100  # milliseconds between steps
        self.last_solver_step = 0

    def draw_board(self):
        """Draw the game board with colored zones"""
        for row in range(self.game.size):
            for col in range(self.game.size):
                x = MARGIN + col * CELL_SIZE
                y = MARGIN + row * CELL_SIZE

                # Get zone color
                zone_id = self.game.zones.get((row, col), 0)
                color = ZONE_COLORS[zone_id % len(ZONE_COLORS)]

                pygame.draw.rect(self.screen, color, (x, y, CELL_SIZE, CELL_SIZE))

                # Draw zone borders (thicker lines between different zones)
                # Top border
                if row == 0 or self.game.zones.get((row - 1, col), -1) != zone_id:
                    pygame.draw.line(self.screen, BLACK, (x, y), (x + CELL_SIZE, y), 3)

                # Bottom border
                if (
                    row == self.game.size - 1
                    or self.game.zones.get((row + 1, col), -1) != zone_id
                ):
                    pygame.draw.line(
                        self.screen,
                        BLACK,
                        (x, y + CELL_SIZE),
                        (x + CELL_SIZE, y + CELL_SIZE),
                        3,
                    )

                # Left border
                if col == 0 or self.game.zones.get((row, col - 1), -1) != zone_id:
                    pygame.draw.line(self.screen, BLACK, (x, y), (x, y + CELL_SIZE), 3)

                # Right border
                if (
                    col == self.game.size - 1
                    or self.game.zones.get((row, col + 1), -1) != zone_id
                ):
                    pygame.draw.line(
                        self.screen,
                        BLACK,
                        (x + CELL_SIZE, y),
                        (x + CELL_SIZE, y + CELL_SIZE),
                        3,
                    )

                # Draw grid lines (thin gray lines)
                pygame.draw.rect(
                    self.screen, DARK_GRAY, (x, y, CELL_SIZE, CELL_SIZE), 1
                )

    def draw_marks(self):
        """Draw X marks on the board"""
        # Draw auto-generated marks (lighter color)
        for row, col in self.game.auto_marks:
            x = MARGIN + col * CELL_SIZE + CELL_SIZE // 2
            y = MARGIN + row * CELL_SIZE + CELL_SIZE // 2

            # Draw X mark with lighter color
            offset = CELL_SIZE // 4
            pygame.draw.line(
                self.screen,
                VERY_LIGHT_GRAY,
                (x - offset, y - offset),
                (x + offset, y + offset),
                2,
            )
            pygame.draw.line(
                self.screen,
                VERY_LIGHT_GRAY,
                (x - offset, y + offset),
                (x + offset, y - offset),
                2,
            )

        # Draw manual marks (darker color)
        for row, col in self.game.marks:
            x = MARGIN + col * CELL_SIZE + CELL_SIZE // 2
            y = MARGIN + row * CELL_SIZE + CELL_SIZE // 2

            # Draw X mark
            offset = CELL_SIZE // 4
            pygame.draw.line(
                self.screen,
                DARK_GRAY,
                (x - offset, y - offset),
                (x + offset, y + offset),
                3,
            )
            pygame.draw.line(
                self.screen,
                DARK_GRAY,
                (x - offset, y + offset),
                (x + offset, y - offset),
                3,
            )

    def draw_queens(self):
        """Draw queens on the board"""
        conflicts = self.game.get_conflicts()

        for row, col in self.game.board:
            x = MARGIN + col * CELL_SIZE + CELL_SIZE // 2
            y = MARGIN + row * CELL_SIZE + CELL_SIZE // 2

            # Draw circle background
            if self.game_won:
                color = GREEN  # All queens are green when puzzle is solved
            else:
                color = RED if (row, col) in conflicts else BLUE
            pygame.draw.circle(self.screen, color, (x, y), CELL_SIZE // 3)

            # Draw crown symbol (simplified as ♕)
            text = self.font.render("♕", True, WHITE)
            text_rect = text.get_rect(center=(x, y))
            self.screen.blit(text, text_rect)

    def draw_win_message(self):
        """Draw victory message with celebration"""
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(220)
        overlay.fill(WHITE)
        self.screen.blit(overlay, (0, 0))

        # Draw a celebratory box
        box_width = 500
        box_height = 250
        box_x = (SCREEN_WIDTH - box_width) // 2
        box_y = (SCREEN_HEIGHT - box_height) // 2

        # Draw shadow
        shadow_rect = pygame.Rect(box_x + 5, box_y + 5, box_width, box_height)
        pygame.draw.rect(self.screen, LIGHT_GRAY, shadow_rect, border_radius=20)

        # Draw main box
        box_rect = pygame.Rect(box_x, box_y, box_width, box_height)
        pygame.draw.rect(self.screen, WHITE, box_rect, border_radius=20)
        pygame.draw.rect(self.screen, GOLD, box_rect, 5, border_radius=20)

        # Draw crown decorations
        crown_font = pygame.font.Font(None, 60)
        crown1 = crown_font.render("👑", True, GOLD)
        crown2 = crown_font.render("👑", True, GOLD)
        self.screen.blit(crown1, (box_x + 30, box_y + 20))
        self.screen.blit(crown2, (box_x + box_width - 70, box_y + 20))

        # Main victory text
        victory_font = pygame.font.Font(None, 56)
        text = victory_font.render("CONGRATULATIONS!", True, GREEN)
        text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, box_y + 70))
        self.screen.blit(text, text_rect)

        # Puzzle solved text
        solved_text = self.font.render("🎉 Puzzle Solved! 🎉", True, GOLD)
        solved_rect = solved_text.get_rect(center=(SCREEN_WIDTH // 2, box_y + 120))
        self.screen.blit(solved_text, solved_rect)

        # Show stats
        moves_text = self.small_font.render(
            f"Total moves: {len(self.game.history)}", True, DARK_GRAY
        )
        moves_rect = moves_text.get_rect(center=(SCREEN_WIDTH // 2, box_y + 160))
        self.screen.blit(moves_text, moves_rect)

        # Instructions
        subtext = self.small_font.render(
            "Press N for new game or ESC to quit", True, BLACK
        )
        subtext_rect = subtext.get_rect(center=(SCREEN_WIDTH // 2, box_y + 200))
        self.screen.blit(subtext, subtext_rect)

        # Draw sparkles around the board
        sparkle_positions = [
            (MARGIN - 20, MARGIN - 20),
            (MARGIN + BOARD_SIZE * CELL_SIZE + 10, MARGIN - 20),
            (MARGIN - 20, MARGIN + BOARD_SIZE * CELL_SIZE + 10),
            (
                MARGIN + BOARD_SIZE * CELL_SIZE + 10,
                MARGIN + BOARD_SIZE * CELL_SIZE + 10,
            ),
        ]
        sparkle_font = pygame.font.Font(None, 40)
        for pos in sparkle_positions:
            sparkle = sparkle_font.render("✨", True, GOLD)
            self.screen.blit(sparkle, pos)

    def start_solver(self):
        """Start the automated solver"""
        self.solver_running = True
        # Save current state
        saved_board = self.game.board.copy()
        saved_marks = self.game.marks.copy()
        saved_auto_marks = self.game.auto_marks.copy()

        # Run solver
        success = self.game.solve_puzzle()

        if success:
            # Check if solved
            if self.game.is_solved():
                self.game_won = True
        else:
            # Restore previous state if solver failed
            self.game.board = saved_board
            self.game.marks = saved_marks
            self.game.auto_marks = saved_auto_marks

        self.solver_running = False

    def stop_solver(self):
        """Stop the automated solver"""
        self.solver_running = False

    def draw_solver_status(self):
        """Draw solver status indicator"""
        # Draw a banner at the top
        banner_height = 40
        banner_rect = pygame.Rect(0, 0, SCREEN_WIDTH, banner_height)
        pygame.draw.rect(self.screen, BLUE, banner_rect)

        text = self.font.render("🤖 AI SOLVER RUNNING...", True, WHITE)
        text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, banner_height // 2))
        self.screen.blit(text, text_rect)

    def draw_help_text(self):
        """Draw help text at the bottom of the screen"""
        help_y = SCREEN_HEIGHT - 25
        help_text = self.small_font.render(
            "S: AI Solve | U: Undo | R: Reset | N: New Game", True, DARK_GRAY
        )
        help_rect = help_text.get_rect(center=(SCREEN_WIDTH // 2, help_y))
        self.screen.blit(help_text, help_rect)

    def get_cell_from_pos(self, pos: Tuple[int, int]) -> Tuple[int, int]:
        """Convert mouse position to board cell coordinates"""
        x, y = pos
        if (
            MARGIN <= x < MARGIN + self.game.size * CELL_SIZE
            and MARGIN <= y < MARGIN + self.game.size * CELL_SIZE
        ):
            col = (x - MARGIN) // CELL_SIZE
            row = (y - MARGIN) // CELL_SIZE
            return (row, col)
        return (-1, -1)

    def run(self):
        """Main game loop"""
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if not self.game_won and not self.solver_running:
                        row, col = self.get_cell_from_pos(event.pos)
                        if row >= 0 and col >= 0:
                            if event.button == 1:  # Left click - place queen
                                self.game.toggle_queen(row, col)
                                # Check if solved
                                if self.game.is_solved():
                                    self.game_won = True
                            elif event.button == 3:  # Right click - mark with X
                                self.game.toggle_mark(row, col)

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_n:
                        # New game
                        self.game.board.clear()
                        self.game.marks.clear()
                        self.game.auto_marks.clear()
                        self.game.history.clear()
                        self.game.generate_puzzle()
                        self.game_won = False
                    elif event.key == pygame.K_r:
                        # Reset current puzzle
                        self.game.board.clear()
                        self.game.marks.clear()
                        self.game.auto_marks.clear()
                        self.game.history.clear()
                        self.game_won = False
                    elif event.key == pygame.K_u or (
                        event.key == pygame.K_z
                        and pygame.key.get_mods() & pygame.KMOD_CTRL
                    ):
                        # Undo (U key or Ctrl+Z)
                        self.game.undo()
                        # Check if still solved after undo
                        if self.game_won and not self.game.is_solved():
                            self.game_won = False
                    elif event.key == pygame.K_s and not self.game_won:
                        # Solve (S key) - toggle solver
                        if not self.solver_running:
                            self.start_solver()
                        else:
                            self.stop_solver()

            # Draw everything
            self.screen.fill(WHITE)
            self.draw_board()
            self.draw_marks()
            self.draw_queens()

            if self.solver_running:
                self.draw_solver_status()

            if not self.game_won:
                self.draw_help_text()

            if self.game_won:
                self.draw_win_message()

            pygame.display.flip()
            self.clock.tick(60)

        pygame.quit()


def main():
    game = QueensGame(BOARD_SIZE)
    visualizer = QueensVisualizer(game)
    visualizer.run()


if __name__ == "__main__":
    main()
