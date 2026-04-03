#!/usr/bin/env python3
"""
JobFinder — scrapes company career pages and emails new listings.

Usage:
  python main.py            # run once immediately
  python main.py --schedule # run daily at the time set in config.yaml
"""

import argparse
import logging
import sys
from pathlib import Path

import schedule
import time
import yaml
from dotenv import load_dotenv

from src.scrapers.base import Job
from src.scrapers.ashby import AshbyScraper
from src.scrapers.greenhouse import GreenhouseScraper
from src.scrapers.html import HTMLScraper
from src.scrapers.lever import LeverScraper
from src.storage import get_new_jobs, init_db, save_jobs
from src.notifier import send_discord_digest
from src.filters import is_matching

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

SCRAPER_MAP = {
    "lever": LeverScraper,
    "greenhouse": GreenhouseScraper,
    "ashby": AshbyScraper,
    "html": HTMLScraper,
}


def load_config() -> dict:
    config_path = Path(__file__).parent / "config.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)


def matches_location(job: Job, keywords: list[str]) -> bool:
    location = job.location.lower()
    # Empty location passes through — better to see a remote/unspecified job than miss it
    if not location:
        return True
    return any(kw in location for kw in keywords)


def run():
    log.info("Starting job scan...")
    config = load_config()
    settings = config.get("settings", {})
    location_keywords = [kw.lower() for kw in settings.get("location_keywords", ["paris"])]

    init_db()

    all_new_jobs: list[Job] = []
    companies = config.get("companies", [])

    for company in companies:
        scraper_cls = SCRAPER_MAP.get(company.get("type"))
        if not scraper_cls:
            log.warning("Unknown type '%s' for %s — skipping", company.get("type"), company.get("name"))
            continue

        try:
            scraper = scraper_cls(company)
            jobs = scraper.fetch_jobs()

            location_ok = [j for j in jobs if matches_location(j, location_keywords)]
            relevant = [j for j in location_ok if is_matching(j)]
            log.info(
                "  → %d/%d match location, %d/%d match role+seniority filter",
                len(location_ok), len(jobs), len(relevant), len(location_ok),
            )

            new_jobs = get_new_jobs(relevant)
            log.info("  → %d new jobs", len(new_jobs))

            save_jobs(relevant)
            all_new_jobs.extend(new_jobs)

        except Exception as exc:
            log.error("Failed to scrape %s: %s", company.get("name"), exc)

    log.info("Scan complete. %d new job(s) across all companies.", len(all_new_jobs))

    if all_new_jobs:
        try:
            send_discord_digest(all_new_jobs)
        except Exception as exc:
            log.error("Failed to send Discord message: %s", exc)
            sys.exit(1)
    else:
        log.info("No new jobs — no message sent.")


def main():
    parser = argparse.ArgumentParser(description="JobFinder career page scraper")
    parser.add_argument(
        "--schedule",
        action="store_true",
        help="Run as a daily scheduler instead of a one-shot scan",
    )
    args = parser.parse_args()

    if args.schedule:
        config = load_config()
        check_time = config.get("settings", {}).get("check_time", "08:00")
        log.info("Scheduler mode — will run daily at %s", check_time)
        schedule.every().day.at(check_time).do(run)
        # Run once immediately on start so you don't wait until tomorrow
        run()
        while True:
            schedule.run_pending()
            time.sleep(60)
    else:
        run()


if __name__ == "__main__":
    main()
