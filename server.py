"""FastAPI backend for the leadgen-ai SaaS.

Run with:
    uvicorn server:app --port 8000 --reload

Serves the REST API consumed by the React frontend (frontend/), and -- when
frontend/dist exists (after `npm run build`) -- also serves the built SPA so
the whole product runs from a single process.
"""

import csv
import io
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


DEMO_EMAIL = "demo@leadgen.ai"
DEMO_PASSWORD = "demo1234"


@app.post("/api/auth/demo")
def demo_login():
    """One-click demo access: get-or-create the shared demo account."""
    user = db.get_user_by_email(DEMO_EMAIL)
    if user is None:
        user = auth.register(DEMO_EMAIL, DEMO_PASSWORD, "Demo User", config.COMPANY_NAME)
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
# Search jobs — chunked pipeline (serverless-safe: no threads, no memory).
# POST /api/search discovers businesses and stores them as a job; the client
# then calls POST /api/search/{id}/step repeatedly, each call auditing +
# scoring a small chunk, until the job reports done.
# ---------------------------------------------------------------------------
STEP_CHUNK_SIZE = 4


class SearchBody(BaseModel):
    niche: str
    city: str
    state: str = ""
    max_results: int = 60


def _job_status(job: dict, message: str = "") -> dict:
    total = job["total"] or 0
    current = job["current"] or 0
    done = job["phase"] in ("done", "error")
    progress = 1.0 if done else (current / total if total else 0.0)
    if not message:
        if job["phase"] == "error":
            message = f"Search failed: {job['error']}"
        elif job["phase"] == "done":
            message = f"Done — {total} leads saved."
        else:
            message = f"Processed {current}/{total} businesses..."
    return {
        "id": job["id"],
        "phase": job["phase"],
        "progress": progress,
        "current": current,
        "total": total,
        "done": done,
        "error": job["error"],
        "lead_count": current,
        "message": message,
    }


@app.post("/api/search")
def start_search(body: SearchBody, user: dict = Depends(current_user)):
    if not body.niche.strip() or not body.city.strip():
        raise HTTPException(status_code=400, detail="Niche and city are required.")
    max_results = max(1, min(60, body.max_results))

    state = meta_data.get_state(body.state)
    state_name = state["name"] if state else body.state
    location = f"{body.city}, {state_name}" if state_name else body.city

    # Per-account daily search cap, checked before the account-wide request cap
    # so one user (or the shared demo login) can't drain the whole day's budget.
    try:
        db.consume_quota(
            "user_searches", config.USER_DAILY_SEARCH_CAP, scope=str(user["id"])
        )
    except db.QuotaExceeded as exc:
        raise HTTPException(status_code=429, detail=str(exc))

    try:
        businesses = discovery.discover_businesses(
            body.niche, location, max_results=max_results
        )
    except db.QuotaExceeded as exc:
        raise HTTPException(status_code=429, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Discovery failed: {exc}")

    job_id = uuid.uuid4().hex
    job = db.create_job(
        job_id, user["id"], body.niche, body.city, body.state, businesses
    )
    if not businesses:
        db.update_job(job_id, phase="done")
        job["phase"] = "done"
        return _job_status(job, message="No businesses found for that search.")
    return _job_status(
        job, message=f"Found {len(businesses)} businesses. Processing..."
    )


@app.post("/api/search/{job_id}/step")
def search_step(job_id: str, user: dict = Depends(current_user)):
    """Process the next chunk of a search job. Called in a loop by the client."""
    job = db.get_job(job_id, user_id=user["id"])
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["phase"] in ("done", "error"):
        return _job_status(job)

    pending = job["pending"] or []
    chunk, rest = pending[:STEP_CHUNK_SIZE], pending[STEP_CHUNK_SIZE:]

    try:
        auditor.audit_businesses(chunk)
        scorer.score_businesses(chunk)
        db.save_leads(chunk, job["niche"], job["city"], job["state"], user["id"])
    except Exception as exc:
        db.update_job(job_id, phase="error", error=str(exc))
        job.update(phase="error", error=str(exc))
        return _job_status(job)

    current = (job["current"] or 0) + len(chunk)
    phase = "done" if not rest else "processing"
    db.update_job(job_id, phase=phase, current=current, pending=rest)
    job.update(phase=phase, current=current)
    last_name = chunk[-1]["name"] if chunk else ""
    return _job_status(
        job,
        message=(
            f"Done — {current} leads saved."
            if phase == "done"
            else f"Scored {current}/{job['total']}: {last_name}"
        ),
    )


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
