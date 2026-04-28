"""Collect Clash Royale card matchup data from RoyaleAPI.

The script uses Selenium with Microsoft Edge because RoyaleAPI pages render
client-side and may require manual CAPTCHA recovery. It writes raw matchup rows
and per-card summary statistics into the local ``data/`` directory.
"""

from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path

import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
PROFILE_DIR = PROJECT_ROOT / "selenium_profile"
RANKINGS_URL = (
    "https://royaleapi.com/cards/popular?"
    "time=7d&mode=grid&cat=TopRanked&sort=rating"
)


def build_driver() -> webdriver.Edge:
    """Launch Edge with a persistent profile for manual CAPTCHA recovery."""
    DATA_DIR.mkdir(exist_ok=True)
    PROFILE_DIR.mkdir(exist_ok=True)

    options = Options()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(f"--user-data-dir={PROFILE_DIR}")
    options.add_argument("--profile-directory=Default")

    driver = webdriver.Edge(options=options)
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {
            "source": """
            Object.defineProperty(navigator, 'webdriver', {
                get: () => false,
            });
            """,
        },
    )
    return driver


def wait_for_selector(driver: webdriver.Edge, css_selector: str, timeout: int = 20) -> None:
    WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, css_selector))
    )


def load_card_names(driver: webdriver.Edge) -> list[str]:
    print(f"Opening card rankings: {RANKINGS_URL}")
    while True:
        try:
            driver.get(RANKINGS_URL)
            wait_for_selector(driver, "[data-card]")
            break
        except Exception:
            retry = input(
                "Rankings page did not load. Complete CAPTCHA, then enter "
                "'y' to retry or 'q' to quit: "
            ).strip().lower()
            if retry == "q":
                return []

    names: list[str] = []
    for element in driver.find_elements(By.CSS_SELECTOR, "[data-card]"):
        name = (element.get_attribute("data-card") or "").strip()
        if name and name not in names:
            names.append(name)
    return names


def extract_matchups(driver: webdriver.Edge, card_name: str) -> tuple[list[dict], dict | None]:
    url = f"https://royaleapi.com/card/{card_name}/matchup?grid=1"
    while True:
        try:
            driver.get(url)
            wait_for_selector(driver, "a.card", timeout=15)
            time.sleep(2)
            break
        except Exception:
            retry = input(
                f"{card_name} page did not load. Complete CAPTCHA, then enter "
                "'y' to retry or 'q' to skip: "
            ).strip().lower()
            if retry == "q":
                return [], None

    rows: list[dict] = []
    total_battles = 0
    for element in driver.find_elements(By.CSS_SELECTOR, "a.card"):
        try:
            opponent = element.find_element(By.TAG_NAME, "img").get_attribute("alt").strip()
            win_text = element.find_element(
                By.CSS_SELECTOR, ".text_container .win"
            ).text.strip()
            battles_text = element.find_element(By.CLASS_NAME, "sample_size").text.strip()

            win_rate = int(win_text) / 100.0
            battles = int(battles_text)
            if not opponent or battles < 5:
                continue

            rows.append(
                {
                    "self": card_name,
                    "opponent": opponent,
                    "win_rate": round(win_rate, 4),
                    "battles": battles,
                }
            )
            total_battles += battles
        except Exception:
            continue

    if not rows:
        return rows, None

    average_win_rate = sum(row["win_rate"] * row["battles"] for row in rows) / total_battles
    variance = (
        sum(row["battles"] * (row["win_rate"] - average_win_rate) ** 2 for row in rows)
        / total_battles
    )
    summary = {
        "Card": card_name,
        "Xi_AvgWinRate": round(average_win_rate, 4),
        "Yi_Variance": round(variance, 6),
        "Total_Battles": total_battles,
    }
    return rows, summary


def write_csv_with_latest_copy(df: pd.DataFrame, dated_path: Path, latest_path: Path) -> None:
    df.to_csv(dated_path, index=False, encoding="utf-8-sig")
    shutil.copyfile(dated_path, latest_path)


def main() -> int:
    try:
        driver = build_driver()
    except Exception as exc:
        print(f"Failed to launch Edge WebDriver: {exc}")
        return 1

    try:
        card_names = load_card_names(driver)
        if not card_names:
            print("No card names were collected.")
            return 1

        print(f"Found {len(card_names)} cards.")
        all_rows: list[dict] = []
        summaries: list[dict] = []

        for index, card_name in enumerate(card_names, start=1):
            print(f"[{index}/{len(card_names)}] Collecting {card_name}")
            rows, summary = extract_matchups(driver, card_name)
            all_rows.extend(rows)
            if summary:
                summaries.append(summary)

        timestamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
        raw_df = pd.DataFrame(all_rows)
        summary_df = pd.DataFrame(summaries)

        write_csv_with_latest_copy(
            raw_df,
            DATA_DIR / f"royaleapi_card_matchups_raw_{timestamp}.csv",
            DATA_DIR / "royaleapi_card_matchups_raw_latest.csv",
        )
        write_csv_with_latest_copy(
            summary_df,
            DATA_DIR / f"card_balance_summary_{timestamp}.csv",
            DATA_DIR / "card_balance_summary_latest.csv",
        )

        print(f"Saved {len(raw_df)} matchup rows and {len(summary_df)} card summaries.")
        return 0
    finally:
        input("Collection complete. Press Enter to close the browser...")
        driver.quit()


if __name__ == "__main__":
    sys.exit(main())
