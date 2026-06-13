"""FastAPI backend for the leadgen-ai SaaS.

Run with:
    uvicorn server:app --port 8000 --reload

Serves the REST API consumed by the React frontend (frontend/), and -- when
frontend/dist exists (after `npm run build`) -- also serves the built SPA so
the whole product runs from a single process.
"""

import csv
import io
import threading
import uuid
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

import auditor
import auth
import config
import db
import discovery
import emailer
import meta_data
import scorer

app = FastAPI(title="leadgen-ai API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Auth plumbing
# ---------------------------------------------------------------------------
def current_user(authorization: str = Header(default="")) -> dict:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    user_id = auth.decode_token(authorization.removeprefix("Bearer ").strip())
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    user = db.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Account no longer exists")
    return user


class RegisterBody(BaseModel):
    email: str
    password: str
    name: str = ""
    company: str = ""


class LoginBody(BaseModel):
    email: str
    password: str


@app.post("/api/auth/register")
def register(body: RegisterBody):
    try:
        user = auth.register(body.email, body.password, body.name, body.company)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"token": auth.create_token(user["id"]), "user": auth.public_user(user)}


@app.post("/api/auth/login")
def login(body: LoginBody):
    try:
        user = auth.authenticate(body.email, body.password)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    return {"token": auth.create_token(user["id"]), "user": auth.public_user(user)}


@app.get("/api/auth/me")
def me(user: dict = Depends(current_user)):
    return {"user": auth.public_user(user)}


# ---------------------------------------------------------------------------
# Metadata for the search UI
# ---------------------------------------------------------------------------
@app.get("/api/meta")
def meta():
    return {
        "app_title": config.APP_TITLE,
        "company_name": config.COMPANY_NAME,
        "states": meta_data.US_STATES,
        "niche_categories": meta_data.NICHE_CATEGORIES,
        "statuses": db.STATUS_OPTIONS,
        "ai_scoring": scorer.azure_configured(),
        "email_enabled": emailer.resend_configured(),
        "sender_name": config.SENDER_NAME,
    }


# ---------------------------------------------------------------------------
# Search jobs (discover -> audit -> score -> save, in a background thread)
# ---------------------------------------------------------------------------
class SearchBody(BaseModel):
    niche: str
    city: str
    state: str = ""
    max_results: int = 60


_jobs: dict[str, dict] = {}
_jobs_lock = threading.Lock()


def _set_job(job_id: str, **updates):
    with _jobs_lock:
        _jobs[job_id].update(updates)


def _run_search_job(job_id: str, user_id: int, body: SearchBody):
    state = meta_data.get_state(body.state)
    state_name = state["name"] if state else body.state
    location = f"{body.city}, {state_name}" if state_name else body.city
    try:
        _set_job(job_id, phase="discovering", message=f"Searching Google for {body.niche} in {location}...")
        businesses = discovery.discover_businesses(
            body.niche, location, max_results=body.max_results
        )
        total = len(businesses)
        if total == 0:
            _set_job(job_id, phase="done", done=True, progress=1.0, lead_count=0,
                     message="No businesses found for that search.")
            return

        _set_job(job_id, total=total, message=f"Found {total} businesses. Auditing websites...")
        auditor.audit_businesses(
            businesses,
            progress_callback=lambda i, t, b: _set_job(
                job_id, phase="auditing", current=i,
                progress=0.1 + 0.4 * (i / t),
                message=f"Auditing {i}/{t}: {b['name']}",
            ),
        )
        scorer.score_businesses(
            businesses,
            progress_callback=lambda i, t, b: _set_job(
                job_id, phase="scoring", current=i,
                progress=0.5 + 0.45 * (i / t),
                message=f"Scoring {i}/{t}: {b['name']}",
            ),
        )
        db.save_leads(businesses, body.niche, body.city, body.state, user_id)
        _set_job(job_id, phase="done", done=True, progress=1.0, lead_count=total,
                 message=f"Done — {total} leads saved.")
    except Exception as exc:
        _set_job(job_id, phase="error", done=True, error=str(exc),
                 message=f"Search failed: {exc}")


@app.post("/api/search")
def start_search(body: SearchBody, user: dict = Depends(current_user)):
    if not body.niche.strip() or not body.city.strip():
        raise HTTPException(status_code=400, detail="Niche and city are required.")
    body.max_results = max(1, min(60, body.max_results))
    job_id = uuid.uuid4().hex
    with _jobs_lock:
        _jobs[job_id] = {
            "id": job_id, "user_id": user["id"], "phase": "starting",
            "progress": 0.0, "current": 0, "total": 0, "done": False,
            "error": None, "lead_count": 0, "message": "Starting search...",
        }
    thread = threading.Thread(
        target=_run_search_job, args=(job_id, user["id"], body), daemon=True
    )
    thread.start()
    return {"job_id": job_id}


@app.get("/api/search/{job_id}")
def search_status(job_id: str, user: dict = Depends(current_user)):
    with _jobs_lock:
        job = _jobs.get(job_id)
    if not job or job["user_id"] != user["id"]:
        raise HTTPException(status_code=404, detail="Job not found")
    return {k: v for k, v in job.items() if k != "user_id"}


# ---------------------------------------------------------------------------
# Leads
# ---------------------------------------------------------------------------
def _lead_filters(
    min_score: int = 0,
    statuses: str = "",
    niche: str = "",
    city: str = "",
    state: str = "",
    q: str = "",
    no_website: bool = False,
) -> dict:
    return {
        "min_score": min_score or None,
        "statuses": [s for s in statuses.split(",") if s] or None,
        "niche": niche or None,
        "city": city or None,
        "state": state or None,
        "search": q or None,
        "no_website_only": no_website,
    }


@app.get("/api/leads")
def list_leads(
    min_score: int = 0,
    statuses: str = "",
    niche: str = "",
    city: str = "",
    state: str = "",
    q: str = "",
    no_website: bool = False,
    sort_by: str = "score",
    sort_dir: str = "desc",
    page: int = 1,
    page_size: int = 25,
    user: dict = Depends(current_user),
):
    filters = _lead_filters(min_score, statuses, niche, city, state, q, no_website)
    page_size = max(1, min(100, page_size))
    page = max(1, page)
    total = db.count_leads(user_id=user["id"], **filters)
    leads = db.get_leads(
        user_id=user["id"], sort_by=sort_by, sort_dir=sort_dir,
        limit=page_size, offset=(page - 1) * page_size, **filters,
    )
    return {
        "leads": leads,
        "total": total,
        "page": page,
        "page_size": page_size,
        "metrics": db.get_metrics(user_id=user["id"]),
        "facets": {
            "niches": db.get_distinct_values("niche", user_id=user["id"]),
            "cities": db.get_distinct_values("city", user_id=user["id"]),
            "states": db.get_distinct_values("state", user_id=user["id"]),
        },
    }


class StatusBody(BaseModel):
    status: str


@app.patch("/api/leads/{lead_id}")
def set_status(lead_id: int, body: StatusBody, user: dict = Depends(current_user)):
    try:
        changed = db.update_status(lead_id, body.status, user_id=user["id"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not changed:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"ok": True, "lead": db.get_lead(lead_id, user_id=user["id"])}


class SendEmailBody(BaseModel):
    to_email: str
    subject: str
    body: str


@app.post("/api/leads/{lead_id}/send")
def send_lead_email(
    lead_id: int, body: SendEmailBody, user: dict = Depends(current_user)
):
    lead = db.get_lead(lead_id, user_id=user["id"])
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    to_email = body.to_email.strip()
    if "@" not in to_email or "." not in to_email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Enter a valid recipient email.")
    if not body.subject.strip() or not body.body.strip():
        raise HTTPException(status_code=400, detail="Subject and body are required.")

    try:
        result = emailer.send_email(to_email, body.subject.strip(), body.body)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    db.record_email_sent(lead_id, to_email, user_id=user["id"])
    return {
        "ok": True,
        "resend_id": result.get("id"),
        "lead": db.get_lead(lead_id, user_id=user["id"]),
    }


@app.get("/api/leads/export")
def export_leads(
    min_score: int = 0,
    statuses: str = "",
    niche: str = "",
    city: str = "",
    state: str = "",
    q: str = "",
    no_website: bool = False,
    user: dict = Depends(current_user),
):
    filters = _lead_filters(min_score, statuses, niche, city, state, q, no_website)
    leads = db.get_leads(user_id=user["id"], **filters)

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([
        "score", "name", "niche", "city", "state", "address", "phone", "website",
        "rating", "review_count", "maps_url", "status", "contact_email",
        "emailed_at", "reasons", "pitch_angle", "outreach_email", "created_at",
    ])
    for lead in leads:
        writer.writerow([
            lead["score"], lead["name"], lead["niche"], lead["city"], lead["state"],
            lead["address"], lead["phone"], lead["website"], lead["rating"],
            lead["review_count"], lead["maps_url"], lead["status"],
            lead.get("contact_email", ""), lead.get("emailed_at", ""),
            "; ".join(lead["reasons"]), lead["pitch_angle"],
            lead["outreach_email"], lead["created_at"],
        ])
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=leads.csv"},
    )


# ---------------------------------------------------------------------------
# Serve the built React app (frontend/dist) when present
# ---------------------------------------------------------------------------
_DIST = Path(__file__).parent / "frontend" / "dist"

if _DIST.exists():

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        candidate = (_DIST / full_path).resolve()
        if full_path and candidate.is_file() and _DIST.resolve() in candidate.parents:
            # Hashed assets are immutable; cache them aggressively.
            if full_path.startswith("assets/"):
                return FileResponse(
                    candidate,
                    headers={"Cache-Control": "public, max-age=31536000, immutable"},
                )
            return FileResponse(candidate)
        # Never cache the SPA shell, so new builds show up immediately.
        return FileResponse(
            _DIST / "index.html", headers={"Cache-Control": "no-cache"}
        )
