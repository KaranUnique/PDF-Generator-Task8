"""
PDF report generator API.

Stage 0: just a health check.
Stages 4-5: the report pipeline lives right inside POST /reports.
No background job - query, render, and save all happen before we
respond. That is allowed here; Stage 4's checkpoint makes you feel
why a background job (A7) would eventually be worth it.
"""
from datetime import date, datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from render import build_html, render_pdf
from report_data import get_all_orders, get_connection, get_report_data

app = FastAPI(title="PDF report generator")

REPORTS_DIR = "reports"


def init_reports_table(conn):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


class GenerateReportRequest(BaseModel):
    force: bool = False


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/reports", status_code=201)
def create_report(body: GenerateReportRequest = GenerateReportRequest()):
    conn = get_connection()
    init_reports_table(conn)

    today = date.today().isoformat()

    # Stage 5: idempotency. Same request twice, same day -> one file.
    if not body.force:
        existing = conn.execute(
            "SELECT id, path, created_at FROM reports WHERE date(created_at) = ? ORDER BY id DESC LIMIT 1",
            (today,),
        ).fetchone()
        if existing is not None:
            conn.close()
            return JSONResponse(
                {"id": existing["id"], "file": f"/reports/{existing['id']}/file"}, status_code=200
            )

    # Query -> render -> store, right here in the request.
    report = get_report_data(conn)
    orders = get_all_orders(conn)
    html = build_html(report, orders)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    cur = conn.execute(
        "INSERT INTO reports (path, created_at) VALUES (?, ?)",
        ("", now),
    )
    report_id = cur.lastrowid
    path = f"{REPORTS_DIR}/{report_id}.pdf"

    render_pdf(html, path)

    conn.execute("UPDATE reports SET path = ? WHERE id = ?", (path, report_id))
    conn.commit()
    conn.close()

    return {"id": report_id, "file": f"/reports/{report_id}/file"}


@app.get("/reports/{report_id}")
def get_report(report_id: int):
    conn = get_connection()
    init_reports_table(conn)
    row = conn.execute("SELECT id, path, created_at FROM reports WHERE id = ?", (report_id,)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="report not found")
    return {"id": row["id"], "created_at": row["created_at"], "file": f"/reports/{row['id']}/file"}


@app.get("/reports/{report_id}/file")
def get_report_file(report_id: int):
    conn = get_connection()
    init_reports_table(conn)
    row = conn.execute("SELECT id, path FROM reports WHERE id = ?", (report_id,)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="report not found")
    # Only this endpoint moves the megabytes. Everything else stays JSON.
    return FileResponse(row["path"], media_type="application/pdf", filename=f"report-{report_id}.pdf")
