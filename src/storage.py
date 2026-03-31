import logging
import sqlite3
from datetime import datetime
from pathlib import Path

from .scrapers.base import Job

log = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent / "data" / "jobs.db"


def init_db():
    DB_PATH.parent.mkdir(exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id          TEXT PRIMARY KEY,
                company     TEXT NOT NULL,
                title       TEXT NOT NULL,
                location    TEXT,
                url         TEXT NOT NULL,
                department  TEXT,
                first_seen  TEXT NOT NULL,
                last_seen   TEXT NOT NULL
            )
        """)
        conn.commit()
    log.debug("Database initialised at %s", DB_PATH)


def get_new_jobs(jobs: list[Job]) -> list[Job]:
    """Return only jobs whose ID is not yet in the database."""
    if not jobs:
        return []
    with sqlite3.connect(DB_PATH) as conn:
        existing_ids = {
            row[0]
            for row in conn.execute("SELECT id FROM jobs")
        }
    return [j for j in jobs if j.id not in existing_ids]


def save_jobs(jobs: list[Job]):
    """Upsert jobs — insert new ones, update last_seen for existing ones."""
    if not jobs:
        return
    now = datetime.now().isoformat()
    with sqlite3.connect(DB_PATH) as conn:
        for job in jobs:
            conn.execute("""
                INSERT INTO jobs (id, company, title, location, url, department, first_seen, last_seen)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET last_seen = excluded.last_seen
            """, (job.id, job.company, job.title, job.location,
                  job.url, job.department, now, now))
        conn.commit()
