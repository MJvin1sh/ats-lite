from fastapi import APIRouter, HTTPException, Query
from models.database import get_connection
from models.schemas import Job
from scrapers.jobs import fetch_all_jobs, fetch_description
import asyncio
from concurrent.futures import ThreadPoolExecutor

_executor = ThreadPoolExecutor(max_workers=2)

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/", response_model=list[Job])
def list_jobs(
    source: str = Query(None),
    location: str = Query(None),
    visa_only: bool = Query(False),
    search: str = Query(None),
    limit: int = Query(1000),
    offset: int = Query(0),
):
    conn = get_connection()
    cur = conn.cursor()

    query = "SELECT * FROM jobs WHERE 1=1"
    params: list = []

    if source:
        query += " AND source = ?"
        params.append(source)
    if location:
        query += " AND location LIKE ?"
        params.append(f"%{location}%")
    if visa_only:
        query += " AND visa_sponsor = 1"
    if search:
        query += " AND (title LIKE ? OR company LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])

    query += " ORDER BY fetched_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    rows = cur.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.post("/sync")
async def sync_jobs():
    """Pull fresh jobs from all sources and upsert into DB."""
    jobs = await fetch_all_jobs()
    conn = get_connection()
    cur = conn.cursor()
    inserted = 0
    for job in jobs:
        try:
            cur.execute(
                """
                INSERT OR IGNORE INTO jobs
                    (title, company, location, url, source, salary, description, posted_date, visa_sponsor)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job["title"], job["company"], job["location"],
                    job["url"], job["source"], job.get("salary"),
                    job.get("description"), job.get("posted_date"),
                    1 if job.get("visa_sponsor") else 0,
                ),
            )
            if cur.rowcount:
                inserted += 1
        except Exception:
            continue
    conn.commit()
    conn.close()
    return {"synced": len(jobs), "new": inserted}


@router.get("/new-count")
def new_job_count():
    conn = get_connection()
    row = conn.execute("SELECT COUNT(*) FROM jobs WHERE is_new = 1").fetchone()
    conn.close()
    return {"count": row[0]}


@router.get("/{job_id}", response_model=Job)
def get_job(job_id: int):
    conn = get_connection()
    row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")
    return dict(row)


@router.get("/{job_id}/description")
async def get_description(job_id: int):
    conn = get_connection()
    row = conn.execute("SELECT url, source, description FROM jobs WHERE id = ?", (job_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")
    # Return cached description if already fetched
    if row["description"]:
        return {"description": row["description"]}
    # Fetch on demand in a thread (creates its own event loop)
    loop = asyncio.get_event_loop()
    desc = await loop.run_in_executor(_executor, fetch_description, row["url"], row["source"] or "")
    if desc:
        conn = get_connection()
        conn.execute("UPDATE jobs SET description = ? WHERE id = ?", (desc, job_id))
        conn.commit()
        conn.close()
    return {"description": desc or "No description available."}


@router.patch("/{job_id}/seen")
def mark_seen(job_id: int):
    conn = get_connection()
    conn.execute("UPDATE jobs SET is_new = 0 WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()
    return {"ok": True}
