import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "ats.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS jobs (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT NOT NULL,
            company     TEXT NOT NULL,
            location    TEXT,
            url         TEXT UNIQUE NOT NULL,
            source      TEXT,
            salary      TEXT,
            description TEXT,
            posted_date TEXT,
            visa_sponsor INTEGER DEFAULT 0,
            fetched_at  TEXT DEFAULT (datetime('now')),
            is_new      INTEGER DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS applications (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id          INTEGER REFERENCES jobs(id) ON DELETE SET NULL,
            company         TEXT NOT NULL,
            title           TEXT NOT NULL,
            location        TEXT,
            url             TEXT,
            status          TEXT DEFAULT 'Interested',
            resume_version  TEXT,
            notes           TEXT,
            applied_date    TEXT,
            last_updated    TEXT DEFAULT (datetime('now'))
        );

        CREATE INDEX IF NOT EXISTS idx_jobs_fetched ON jobs(fetched_at);
        CREATE INDEX IF NOT EXISTS idx_apps_status  ON applications(status);
    """)

    conn.commit()
    conn.close()
