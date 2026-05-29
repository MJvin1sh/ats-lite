from fastapi import APIRouter, HTTPException
from models.database import get_connection
from models.schemas import ApplicationCreate, ApplicationUpdate, Application

router = APIRouter(prefix="/applications", tags=["applications"])


@router.get("/", response_model=list[Application])
def list_applications():
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM applications ORDER BY last_updated DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.post("/", response_model=Application)
def create_application(body: ApplicationCreate):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO applications
            (job_id, company, title, location, url, status, resume_version, notes, applied_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            body.job_id, body.company, body.title, body.location,
            body.url, body.status, body.resume_version, body.notes, body.applied_date,
        ),
    )
    conn.commit()
    row = conn.execute(
        "SELECT * FROM applications WHERE id = ?", (cur.lastrowid,)
    ).fetchone()
    conn.close()
    return dict(row)


@router.patch("/{app_id}", response_model=Application)
def update_application(app_id: int, body: ApplicationUpdate):
    conn = get_connection()
    existing = conn.execute(
        "SELECT * FROM applications WHERE id = ?", (app_id,)
    ).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Application not found")

    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        conn.close()
        return dict(existing)

    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [app_id]
    conn.execute(
        f"UPDATE applications SET {set_clause}, last_updated = datetime('now') WHERE id = ?",
        values,
    )
    conn.commit()
    row = conn.execute(
        "SELECT * FROM applications WHERE id = ?", (app_id,)
    ).fetchone()
    conn.close()
    return dict(row)


@router.delete("/{app_id}")
def delete_application(app_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM applications WHERE id = ?", (app_id,))
    conn.commit()
    conn.close()
    return {"ok": True}


@router.get("/stats/summary")
def get_stats():
    conn = get_connection()
    rows = conn.execute(
        "SELECT status, COUNT(*) as count FROM applications GROUP BY status"
    ).fetchall()
    total_jobs = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    new_jobs = conn.execute("SELECT COUNT(*) FROM jobs WHERE is_new = 1").fetchone()[0]
    conn.close()
    status_map = {r["status"]: r["count"] for r in rows}
    return {
        "total_jobs": total_jobs,
        "new_jobs": new_jobs,
        "applications": status_map,
        "total_applications": sum(status_map.values()),
    }
