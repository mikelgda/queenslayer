#!/usr/bin/env python3
"""Parse empty board HTML, solve queens by zones (colors), and apply solution via Selenium.

Usage:
    python solve_online.py --url "https://..." [--headless]

Requires: beautifulsoup4, selenium, webdriver-manager
"""

import argparse
import math
import time
from collections import defaultdict
from typing import Dict, List, Tuple

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.common import TimeoutException
from selenium.common.exceptions import NoSuchElementException

# Services / options for Chrome and Edge
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager


def parse_from_soup(
    soup: BeautifulSoup,
) -> Tuple[int, Dict[int, str], Dict[str, List[int]], List[int]]:
    """Return board size n, mapping idx->color_name, color->list[idx], and list of fixed queen idxs."""

    # Support both old and new selectors
    cells = soup.select("[data-cell-idx]")
    idx_to_color: Dict[int, str] = {}
    color_groups: Dict[str, List[int]] = defaultdict(list)
    fixed_queens: List[int] = []

    for el in cells:
        try:
            idx = int(el.get("data-cell-idx"))
        except Exception:
            continue
        aria = (el.get("aria-label") or "").strip()
        # aria-label like: 'Celda de color Coral brillante vacía, fila 1, columna 2'
        # or: 'Reina de color Beige cálido, fila 1, columna 3'

        # Determine color
        color = "unknown"
        if "color" in aria:
            try:
                # Split by 'color' and take until comma
                after = aria.split("color", 1)[1]
                color = after.split(",", 1)[0].strip()
                # Remove common noise words
                for noise in ["vacía", "vacia"]:
                    color = color.replace(noise, "").strip()
            except Exception:
                color = aria

        if "Reina" in aria or "reina" in aria.lower():
            fixed_queens.append(idx)

        idx_to_color[idx] = color
        color_groups[color].append(idx)

    total = len(idx_to_color)
    n = int(math.sqrt(total))
    if n * n != total:
        raise SystemExit(f"Unexpected total cells {total}, not a perfect square")

    return n, idx_to_color, color_groups, fixed_queens


def print_board(n: int, idx_to_color: Dict[int, str], fixed_queens: List[int]):
    """Print ASCII representation of the board colors and fixed queens."""
    print(f"\nBoard Representation ({n}x{n}):")
    # Mapping colors to letters/symbols for display
    unique_colors = sorted(set(idx_to_color.values()))
    color_map = {color: chr(65 + i % 26) for i, color in enumerate(unique_colors)}

    print("   " + " ".join(f"{c:1}" for c in range(n)))
    for r in range(n):
        row_str = f"{r:2} "
        for c in range(n):
            idx = r * n + c
            char = color_map.get(idx_to_color.get(idx, "unknown"), "?")
            if idx in fixed_queens:
                row_str += "Q "
            else:
                row_str += f"{char} "
        print(row_str)
    print("\nLegend:")
    for color, char in color_map.items():
        print(f"  {char}: {color}")
    print()


def solve_by_zones(
    n: int, color_groups: Dict[str, List[int]], fixed_queens: List[int]
) -> List[int]:
    """Backtracking: place one queen per color group (zone).
    Fixed queens are already placed and cannot be moved.
    """

    def idx_to_rc(idx: int):
        return divmod(idx, n)

    def is_adjacent(r1: int, c1: int, r2: int, c2: int):
        return max(abs(r1 - r2), abs(c1 - c2)) <= 1

    # Start with fixed queens
    used_rows = set()
    used_cols = set()
    fixed_idxs = set(fixed_queens)

    for idx in fixed_queens:
        r, c = idx_to_rc(idx)
        used_rows.add(r)
        used_cols.add(c)

    # Sort zones by fewest candidates, but skip zones already covered by fixed queens
    zones_to_solve = []
    fixed_zones = set()
    for color, candidates in color_groups.items():
        overlap = [idx for idx in candidates if idx in fixed_idxs]
        if overlap:
            fixed_zones.add(color)
        else:
            zones_to_solve.append((color, candidates))

    zones_to_solve.sort(key=lambda x: len(x[1]))

    placed_in_zones = [None] * len(zones_to_solve)

    def backtrack(i: int) -> bool:
        if i >= len(zones_to_solve):
            return True

        color, candidates = zones_to_solve[i]
        for idx in candidates:
            r, c = idx_to_rc(idx)
            if r in used_rows or c in used_cols:
                continue

            # Conflict with other placed queens (including fixed ones)
            conflict = False
            # Check against fixed queens
            for f_idx in fixed_queens:
                fr, fc = idx_to_rc(f_idx)
                if is_adjacent(r, c, fr, fc):
                    conflict = True
                    break
            if conflict:
                continue

            # Check against currently placed queens in backtracking
            for p_idx in placed_in_zones[:i]:
                if p_idx is None:
                    continue
                pr, pc = idx_to_rc(p_idx)
                if is_adjacent(r, c, pr, pc):
                    conflict = True
                    break
            if conflict:
                continue

            placed_in_zones[i] = idx
            used_rows.add(r)
            used_cols.add(c)
            if backtrack(i + 1):
                return True
            placed_in_zones[i] = None
            used_rows.remove(r)
            used_cols.remove(c)

        return False

    if not backtrack(0):
        raise SystemExit("No solution found accounting for pre-placed queens")

    return list(fixed_idxs) + [x for x in placed_in_zones if x is not None]


def apply_solution_with_driver(driver: webdriver.Remote, solution_idxs: List[int]):
    """Apply clicks quickly but reliably by dispatching real pointer events."""

    def dispatch_click_js(el):
        # Dispatch mousedown, mouseup, and click events to ensure the app registers them
        driver.execute_script(
            """
            var el = arguments[0];
            var events = ['mousedown', 'mouseup', 'click'];
            events.forEach(function(name) {
                var evt = new MouseEvent(name, {
                    view: window,
                    bubbles: true,
                    cancelable: true
                });
                el.dispatchEvent(evt);
            });
        """,
            el,
        )

    def get_state_js(el):
        return driver.execute_script(
            """
            var el = arguments[0];
            var aria = (el.getAttribute('aria-label') || '').toLowerCase();
            if (aria.includes('reina') || el.querySelector('svg[data-testid="queen-svg"], .cell-input--queen')) return 'queen';
            if (aria.includes('equis') || aria.includes('tacha') || el.querySelector('svg[data-testid="cross-svg"]')) return 'cross';
            return 'empty';
        """,
            el,
        )

    def verified_click(el, target):
        """Click and verify state change, checking BEFORE each attempt."""
        for _ in range(5):
            current = get_state_js(el)
            if current == target:
                return True
            # If we were aiming for cross but accidentally hit queen, we're still good to proceed
            if target == "cross" and current == "queen":
                return True

            dispatch_click_js(el)
            start_time = time.time()
            while time.time() - start_time < 0.2:
                new_state = get_state_js(el)
                if new_state == target:
                    return True
                if target == "cross" and new_state == "queen":
                    return True
                time.sleep(0.01)
        return False

    print(f"Applying solution for {len(solution_idxs)} cells...")
    for idx in solution_idxs:
        sel = f'[data-cell-idx="{idx}"]'
        try:
            cell = driver.find_element(By.CSS_SELECTOR, sel)
        except NoSuchElementException:
            continue

        state = get_state_js(cell)
        if state == "queen":
            continue

        if state == "cross":
            verified_click(cell, "queen")
        else:
            if verified_click(cell, "cross"):
                verified_click(cell, "queen")

        # Tiny gap to allow the browser thread to catch up if needed
        time.sleep(0.01)

    print("Solution applied.")


def fetch_page_and_parse(
    url: str,
    headless: bool = False,
    browser: str = "chrome",
    binary: str | None = None,
    driver_path: str | None = None,
    profile_dir: str | None = None,
) -> tuple[WebDriver, BeautifulSoup, BeautifulSoup]:
    """Start a Selenium driver, load `url`, and parse the board container into BeautifulSoup.

    Returns (driver, soup, board_container) where `board_container` is the BeautifulSoup
    element containing the board (preferred: <ntable>, fallback: [data-testid="interactive-grid"]).
    """
    # Build driver depending on requested browser
    if browser.lower() == "edge":
        options = EdgeOptions()
        if headless:
            options.add_argument("--headless=new")
            options.add_argument("--disable-gpu")
        if binary:
            options.binary_location = binary
        if profile_dir:
            options.add_argument(f"user-data-dir={profile_dir}")
        if driver_path:
            driver = webdriver.Edge(service=EdgeService(driver_path), options=options)
        else:
            try:
                driver = webdriver.Edge(options=options)
            except Exception as e2:
                print(f"Error: Failed to start Edge driver: {e2}")
                raise SystemExit(1)
    elif browser.lower() == "safari":
        # Safari uses the system `safaridriver`. It doesn't support a custom binary.
        if binary:
            print(
                "Warning: --binary ignored for Safari (safaridriver uses system Safari)"
            )
        if headless:
            print(
                "Warning: Safari does not support headless mode via safaridriver; running visible browser"
            )
        driver = webdriver.Safari()
    else:
        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument("--headless=new")
            options.add_argument("--disable-gpu")
        if profile_dir:
            options.add_argument(f"user-data-dir={profile_dir}")
        if binary:
            options.binary_location = binary
        if driver_path:
            driver = webdriver.Chrome(
                service=ChromeService(driver_path), options=options
            )
        else:
            try:
                print("Attempting to install/update Chrome driver...")
                driver_path = ChromeDriverManager().install()
                driver = webdriver.Chrome(
                    service=ChromeService(driver_path), options=options
                )
            except Exception as e:
                print(
                    f"Warning: Could not install Chrome driver via webdriver_manager: {e}"
                )
                print("Falling back to system Chrome driver (must be on PATH)...")
                try:
                    driver = webdriver.Chrome(options=options)
                except Exception as e2:
                    print(f"Error: Failed to start Chrome driver: {e2}")
                    raise SystemExit(1)

    wait = WebDriverWait(driver, 15)
    driver.get(url)

    # 0. Detect if we are on a login/checkpoint page
    def is_login_page(d):
        return (
            "login" in d.current_url.lower()
            or "checkpoint" in d.current_url.lower()
            or d.find_elements(By.ID, "username")
            or d.find_elements(By.NAME, "session_key")
        )

    if is_login_page(driver):
        print("\n*** LOGIN DETECTED ***")
        print("It seems you are not logged in or LinkedIn is asking for verification.")
        print("Please log in manually in the browser window that just opened.")
        print("Once you are on the game page, the script will automatically continue.")

        # Wait until the URL no longer looks like a login page and contains 'queens' (or similar)
        WebDriverWait(driver, 600).until(
            lambda d: (
                not is_login_page(d)
                and (
                    "queens" in d.current_url.lower()
                    or d.find_elements(By.TAG_NAME, "ntable")
                    or d.find_elements(
                        By.CSS_SELECTOR, '[data-testid="interactive-grid"]'
                    )
                    or d.find_elements(By.CSS_SELECTOR, "section.queens-board")
                    or d.find_elements(By.ID, "launch-footer-start-button")
                )
            )
        )
        print("Login detected as complete (or bypassed). Proceeding...")
        time.sleep(2)  # Extra buffer

    # 1. Handle Cookie Banner (if present)
    try:
        # Reduced timeout for cookie banner as it might not be present with a user profile
        cookie_wait = WebDriverWait(driver, 1)
        # Looking for the "Deny" button in the cookie banner
        # Class: artdeco-global-alert-action, data-control-name: urn:li:control:ga-cookie.consent.accept.v4
        cookie_button = cookie_wait.until(
            EC.element_to_be_clickable(
                (
                    By.CSS_SELECTOR,
                    'button[data-control-name*="ga-cookie.consent.deny.v4"]',
                )
            )
        )
        print("Found cookie consent banner, denying...")
        cookie_button.click()
        time.sleep(0.5)  # Brief wait for banner to disappear
    except TimeoutException:
        # If not found, just proceed
        print("No cookie banner found or already handled.")

    # 2. Handle Iframe
    # If we are on the main games page, the game is usually in an iframe.
    try:
        # Wait for either the board (direct), the start button (direct), or an iframe
        wait.until(
            lambda d: (
                d.find_elements(By.TAG_NAME, "ntable")
                or d.find_elements(By.CSS_SELECTOR, '[data-testid="interactive-grid"]')
                or d.find_elements(By.CSS_SELECTOR, "section.queens-board")
                or d.find_elements(By.ID, "launch-footer-start-button")
                or d.find_elements(By.TAG_NAME, "iframe")
            )
        )

        board_in_main = (
            driver.find_elements(By.TAG_NAME, "ntable")
            or driver.find_elements(By.CSS_SELECTOR, '[data-testid="interactive-grid"]')
            or driver.find_elements(By.CSS_SELECTOR, "section.queens-board")
            or driver.find_elements(By.ID, "launch-footer-start-button")
        )

        if not board_in_main and driver.find_elements(By.TAG_NAME, "iframe"):
            iframe = driver.find_element(By.TAG_NAME, "iframe")
            print(
                f"Switching to iframe: {iframe.get_attribute('title') or 'game iframe'}"
            )
            driver.switch_to.frame(iframe)
    except Exception as e:
        print(f"Error finding game container or iframe: {e}")

    def find_board_or_button(d):
        button = d.find_elements(By.ID, "launch-footer-start-button")
        if button and button[0].is_displayed():
            return "button"
        board = (
            d.find_elements(By.TAG_NAME, "ntable")
            or d.find_elements(By.CSS_SELECTOR, '[data-testid="interactive-grid"]')
            or d.find_elements(By.CSS_SELECTOR, "section.queens-board")
        )
        if board:
            return "board"
        return False

    try:
        # Wait for either board or the 'Start playing' button (within current context/iframe)
        result = wait.until(find_board_or_button)
        if result == "button":
            print("Found 'Start playing' button, clicking it...")
            driver.find_element(By.ID, "launch-footer-start-button").click()
            print("Waiting for game to load...")
            time.sleep(2)  # Pause so user can see the transition

            # Dismiss tutorial if it exists
            try:
                dismiss_button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable(
                        (
                            By.CSS_SELECTOR,
                            "button.artdeco-modal__dismiss, button[aria-label='Descartar']",
                        )
                    )
                )
                print("Found tutorial dismissal button, clicking it...")
                dismiss_button.click()
                print("Tutorial dismissed, waiting for board...")
                time.sleep(2)  # Pause to see the tutorial close
            except Exception:
                print("No dismissal button found, proceeding...")

            # Wait for board again
            wait.until(
                lambda d: (
                    d.find_elements(By.TAG_NAME, "ntable")
                    or d.find_elements(
                        By.CSS_SELECTOR, '[data-testid="interactive-grid"]'
                    )
                    or d.find_elements(By.CSS_SELECTOR, "section.queens-board")
                )
            )
        else:
            print("Board detected immediately, skipping start screens.")
    except Exception as e:
        print(f"Error waiting for board: {e}")
        driver.quit()
        raise SystemExit(1)

    # Final capture of the board for parsing
    soup = BeautifulSoup(driver.page_source, "html.parser")
    board = (
        soup.find("ntable")
        or soup.select_one('[data-testid="interactive-grid"]')
        or soup.select_one("section.queens-board")
    )

    if board is None:
        print(
            "Could not locate board container (ntable, interactive-grid, or queens-board) in page source"
        )
        driver.quit()
        raise SystemExit(1)

    return driver, soup, board


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "--url",
        required=True,
        help="URL of the live game to control (or file:/// path)",
    )
    p.add_argument("--headless", action="store_true")
    p.add_argument(
        "--browser",
        choices=["chrome", "edge", "safari"],
        default="chrome",
        help="Browser to use (chrome, edge or safari)",
    )
    p.add_argument(
        "--binary",
        required=False,
        help="Path to browser binary if it's not on PATH (Chrome or Edge). Ignored for Safari",
    )
    p.add_argument(
        "--driver-path",
        required=False,
        help="Path to local WebDriver executable to use instead of downloading (ChromeDriver or msedgedriver)",
    )
    p.add_argument(
        "--profile-dir",
        required=False,
        help="Path to browser profile directory to persist login (Chrome/Edge only)",
    )
    args = p.parse_args()
    # Fetch the page, parse the board container and reuse the driver
    driver, soup, board = fetch_page_and_parse(
        args.url,
        headless=args.headless,
        browser=args.browser,
        binary=args.binary,
        driver_path=args.driver_path,
        profile_dir=args.profile_dir,
    )

    n, idx_to_color, color_groups, fixed_queens = parse_from_soup(board)
    print(f"Parsed board size {n}x{n}, {len(color_groups)} color zones")
    if fixed_queens:
        print(
            f"Detected {len(fixed_queens)} pre-placed queens at indices: {fixed_queens}"
        )

    print_board(n, idx_to_color, fixed_queens)

    solution = solve_by_zones(n, color_groups, fixed_queens)
    print("Solution indexes (one per zone):", solution)

    apply_solution_with_driver(driver, solution)

    input("\nSolution applied. Press Enter to exit and close the browser...")
    driver.quit()


if __name__ == "__main__":
    main()
