"""Supabase Postgres persistence for X-traordinary LeadGen.

Tables:
  users        -- registered accounts (email + salted PBKDF2 password hash)
  leads        -- every discovered + audited + scored lead, scoped to a user
  search_jobs  -- chunked search pipeline state (serverless-safe)

Connects through the Supabase transaction pooler (DATABASE_URL, port 6543),
which is required for serverless platforms like Vercel. A fresh connection is
opened per operation; the pooler handles reuse.

Leads are deduplicated per user on a SHA-256 hash of (user_id + name +
address), so re-running the same search updates the existing row instead of
inserting duplicates while preserving any outreach status the user has set.
"""

import hashlib
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json

import config

STATUS_OPTIONS = ["new", "contacted", "replied", "won", "lost"]
SORTABLE_COLUMNS = {"score", "name", "created_at", "rating", "review_count", "city"}

_schema_applied = False


def _connect() -> psycopg.Connection:
    if not config.DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL is not set. Add your Supabase transaction pooler "
            "connection string (port 6543) to .env."
        )
    return psycopg.connect(config.DATABASE_URL, row_factory=dict_row)


def init_schema() -> None:
    """Apply schema.sql (idempotent). Called once per process."""
    global _schema_applied
    if _schema_applied:
        return
    sql = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    with _connect() as conn:
        conn.execute(sql)
    _schema_applied = True


def _dedupe_hash(user_id: int | None, name: str, address: str) -> str:
    key = (
        f"{user_id or 0}|{(name or '').strip().lower()}|"
        f"{(address or '').strip().lower()}"
    )
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Spend guardrails
# ---------------------------------------------------------------------------
class QuotaExceeded(RuntimeError):
    """A daily spend cap was hit. Never retry — the cap resets at UTC midnight."""


def _period_key(period: str) -> str:
    """UTC bucket a quota counts against: '2026-07-27' or '2026-07'."""
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m") if period == "month" else now.date().isoformat()


def consume_quota(
    metric: str, cap: int, amount: int = 1, scope: str = "", period: str = "day"
) -> int:
    """Reserve `amount` units of a daily or monthly quota, atomically.

    The increment and the read happen in one statement, so concurrent
    serverless invocations can never both slip under the same cap. Callers
    must reserve BEFORE spending money, not after -- a crash between the two
    over-counts (safe), while the reverse under-counts (expensive).

    Returns the running total for the period. Raises QuotaExceeded if this
    reservation would push the total past `cap`.
    """
    init_schema()
    with _connect() as conn:
        row = conn.execute(
            "INSERT INTO api_usage (day, metric, scope, count)"
            " VALUES (%s, %s, %s, %s)"
            " ON CONFLICT (day, metric, scope)"
            " DO UPDATE SET count = api_usage.count + EXCLUDED.count"
            " RETURNING count",
            (_period_key(period), metric, scope, amount),
        ).fetchone()
    used = row["count"]
    if used > cap:
        resets = "at midnight UTC" if period == "day" else "on the 1st"
        raise QuotaExceeded(
            f"{period.capitalize()}ly limit reached for {metric} "
            f"({used - amount}/{cap} used). This resets {resets}."
        )
    return used


def quota_used(metric: str, scope: str = "", period: str = "day") -> int:
    """Running total for a metric this period (0 if nothing recorded yet)."""
    init_schema()
    with _connect() as conn:
        row = conn.execute(
            "SELECT count FROM api_usage WHERE day = %s AND metric = %s"
            " AND scope = %s",
            (_period_key(period), metric, scope),
        ).fetchone()
    return row["count"] if row else 0


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
def create_user(email: str, password_hash: str, name: str, company: str) -> dict:
    """Insert a new user. Raises ValueError if the email is taken."""
    init_schema()
    with _connect() as conn:
        try:
            row = conn.execute(
                "INSERT INTO users (email, password_hash, name, company, created_at)"
                " VALUES (%s, %s, %s, %s, %s) RETURNING *",
                (email.strip().lower(), password_hash, name, company, _now()),
            ).fetchone()
        except psycopg.errors.UniqueViolation:
            raise ValueError("An account with this email already exists.")
    return dict(row)


def get_user_by_email(email: str) -> dict | None:
    init_schema()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = %s", (email.strip().lower(),)
        ).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: int) -> dict | None:
    init_schema()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE id = %s", (user_id,)
        ).fetchone()
    return dict(row) if row else None


# ---------------------------------------------------------------------------
# Leads
# ---------------------------------------------------------------------------
def save_lead(
    business: dict,
    niche: str,
    city: str,
    state: str = "",
    user_id: int | None = None,
) -> int:
    """Insert or update one fully-processed business dict.

    Expects 'audit' and 'scoring' keys to be present on the business.
    Returns the lead's row id. Existing leads keep their status.
    """
    scoring = business.get("scoring", {})
    dedupe = _dedupe_hash(
        user_id, business.get("name", ""), business.get("address", "")
    )

    with _connect() as conn:
        row = conn.execute(
            """
            INSERT INTO leads (
                user_id, dedupe_hash, niche, city, state, name, address, phone,
                website, rating, review_count, maps_url, audit_json, score,
                reasons_json, pitch_angle, outreach_email, status, created_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                      %s, %s, %s, 'new', %s)
            ON CONFLICT (dedupe_hash) DO UPDATE SET
                niche = EXCLUDED.niche,
                city = EXCLUDED.city,
                state = EXCLUDED.state,
                phone = EXCLUDED.phone,
                website = EXCLUDED.website,
                rating = EXCLUDED.rating,
                review_count = EXCLUDED.review_count,
                maps_url = EXCLUDED.maps_url,
                audit_json = EXCLUDED.audit_json,
                score = EXCLUDED.score,
                reasons_json = EXCLUDED.reasons_json,
                pitch_angle = EXCLUDED.pitch_angle,
                outreach_email = EXCLUDED.outreach_email
            RETURNING id
            """,
            (
                user_id,
                dedupe,
                niche,
                city,
                state,
                business.get("name", ""),
                business.get("address", ""),
                business.get("phone", ""),
                business.get("website", ""),
                business.get("rating"),
                business.get("review_count"),
                business.get("maps_url", ""),
                Json(business.get("audit", {})),
                scoring.get("score"),
                Json(scoring.get("reasons", [])),
                scoring.get("pitch_angle", ""),
                scoring.get("outreach_email", ""),
                _now(),
            ),
        ).fetchone()
        return row["id"]


def save_leads(
    businesses: list[dict],
    niche: str,
    city: str,
    state: str = "",
    user_id: int | None = None,
) -> list[int]:
    """Save a batch of processed businesses. Returns the list of row ids."""
    return [save_lead(b, niche, city, state, user_id) for b in businesses]


def _build_filters(
    user_id: int | None,
    min_score: int | None,
    statuses: list[str] | None,
    niche: str | None,
    city: str | None,
    state: str | None,
    search: str | None,
    no_website_only: bool,
) -> tuple[str, list]:
    clauses, params = [], []
    if user_id is not None:
        clauses.append("user_id = %s")
        params.append(user_id)
    if min_score is not None:
        clauses.append("score >= %s")
        params.append(min_score)
    if statuses:
        clauses.append(f"status IN ({','.join(['%s'] * len(statuses))})")
        params.extend(statuses)
    if niche:
        clauses.append("niche = %s")
        params.append(niche)
    if city:
        clauses.append("city = %s")
        params.append(city)
    if state:
        clauses.append("state = %s")
        params.append(state)
    if search:
        clauses.append(
            "(name ILIKE %s OR address ILIKE %s OR website ILIKE %s OR phone ILIKE %s)"
        )
        params.extend([f"%{search}%"] * 4)
    if no_website_only:
        clauses.append("(website IS NULL OR website = '')")
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    return where, params


def _row_to_lead(row: dict) -> dict:
    lead = dict(row)
    lead["audit"] = lead.pop("audit_json") or {}
    lead["reasons"] = lead.pop("reasons_json") or []
    lead.pop("dedupe_hash", None)
    return lead


def get_leads(
    min_score: int | None = None,
    statuses: list[str] | None = None,
    niche: str | None = None,
    city: str | None = None,
    state: str | None = None,
    search: str | None = None,
    no_website_only: bool = False,
    user_id: int | None = None,
    sort_by: str = "score",
    sort_dir: str = "desc",
    limit: int | None = None,
    offset: int = 0,
) -> list[dict]:
    """Fetch leads with filters, search, sorting and optional pagination."""
    if sort_by not in SORTABLE_COLUMNS:
        sort_by = "score"
    direction = "ASC" if sort_dir.lower() == "asc" else "DESC"

    where, params = _build_filters(
        user_id, min_score, statuses, niche, city, state, search, no_website_only
    )
    query = (
        f"SELECT * FROM leads{where} "
        f"ORDER BY {sort_by} {direction} NULLS LAST, name ASC"
    )
    if limit is not None:
        query += " LIMIT %s OFFSET %s"
        params.extend([limit, offset])

    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_lead(row) for row in rows]


def count_leads(
    min_score: int | None = None,
    statuses: list[str] | None = None,
    niche: str | None = None,
    city: str | None = None,
    state: str | None = None,
    search: str | None = None,
    no_website_only: bool = False,
    user_id: int | None = None,
) -> int:
    where, params = _build_filters(
        user_id, min_score, statuses, niche, city, state, search, no_website_only
    )
    with _connect() as conn:
        row = conn.execute(
            f"SELECT COUNT(*) AS n FROM leads{where}", params
        ).fetchone()
    return row["n"]


def get_metrics(user_id: int | None = None) -> dict:
    """Aggregate stats for the dashboard header."""
    where, params = ("", [])
    if user_id is not None:
        where, params = " WHERE user_id = %s", [user_id]
    with _connect() as conn:
        row = conn.execute(
            f"""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN website IS NULL OR website = '' THEN 1 ELSE 0 END)
                    AS no_website,
                AVG(score) AS avg_score,
                SUM(CASE WHEN score >= 80 THEN 1 ELSE 0 END) AS hot,
                SUM(CASE WHEN status = 'won' THEN 1 ELSE 0 END) AS won
            FROM leads{where}
            """,
            params,
        ).fetchone()
    return {
        "total": row["total"] or 0,
        "no_website": row["no_website"] or 0,
        "avg_score": round(float(row["avg_score"] or 0), 1),
        "hot": row["hot"] or 0,
        "won": row["won"] or 0,
    }


def get_distinct_values(column: str, user_id: int | None = None) -> list[str]:
    """Distinct values for a filterable column (niche, city, state, status)."""
    if column not in ("niche", "city", "state", "status"):
        raise ValueError(f"Unsupported filter column: {column}")
    query = f"SELECT DISTINCT {column} AS v FROM leads"
    params: list = []
    if user_id is not None:
        query += " WHERE user_id = %s"
        params.append(user_id)
    query += f" ORDER BY {column}"
    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()
    return [row["v"] for row in rows if row["v"]]


def update_status(lead_id: int, status: str, user_id: int | None = None) -> bool:
    """Update the outreach status of a lead. Returns True if a row changed."""
    if status not in STATUS_OPTIONS:
        raise ValueError(f"Invalid status '{status}'. Options: {STATUS_OPTIONS}")
    query = "UPDATE leads SET status = %s WHERE id = %s"
    params: list = [status, lead_id]
    if user_id is not None:
        query += " AND user_id = %s"
        params.append(user_id)
    with _connect() as conn:
        cursor = conn.execute(query, params)
        return cursor.rowcount > 0


def record_email_sent(lead_id: int, contact_email: str, user_id: int | None = None) -> None:
    """Store the recipient address and sent timestamp; advance status to
    'contacted' if the lead was still new."""
    query = (
        "UPDATE leads SET contact_email = %s, emailed_at = %s, "
        "status = CASE WHEN status = 'new' THEN 'contacted' ELSE status END "
        "WHERE id = %s"
    )
    params: list = [contact_email, _now(), lead_id]
    if user_id is not None:
        query += " AND user_id = %s"
        params.append(user_id)
    with _connect() as conn:
        conn.execute(query, params)


def get_lead(lead_id: int, user_id: int | None = None) -> dict | None:
    query = "SELECT * FROM leads WHERE id = %s"
    params: list = [lead_id]
    if user_id is not None:
        query += " AND user_id = %s"
        params.append(user_id)
    with _connect() as conn:
        row = conn.execute(query, params).fetchone()
    return _row_to_lead(row) if row else None


# ---------------------------------------------------------------------------
# Search jobs (chunked pipeline state)
# ---------------------------------------------------------------------------
def create_job(
    job_id: str,
    user_id: int,
    niche: str,
    city: str,
    state: str,
    pending: list[dict],
) -> dict:
    """Store a freshly-discovered business list as a job awaiting processing."""
    with _connect() as conn:
        row = conn.execute(
            """
            INSERT INTO search_jobs
                (id, user_id, niche, city, state, phase, current, total,
                 pending, created_at)
            VALUES (%s, %s, %s, %s, %s, 'processing', 0, %s, %s, %s)
            RETURNING *
            """,
            (job_id, user_id, niche, city, state, len(pending), Json(pending), _now()),
        ).fetchone()
    return dict(row)


def get_job(job_id: str, user_id: int | None = None) -> dict | None:
    query = "SELECT * FROM search_jobs WHERE id = %s"
    params: list = [job_id]
    if user_id is not None:
        query += " AND user_id = %s"
        params.append(user_id)
    with _connect() as conn:
        row = conn.execute(query, params).fetchone()
    return dict(row) if row else None


def update_job(
    job_id: str,
    phase: str | None = None,
    current: int | None = None,
    error: str | None = None,
    pending: list[dict] | None = None,
) -> None:
    sets, params = [], []
    if phase is not None:
        sets.append("phase = %s")
        params.append(phase)
    if current is not None:
        sets.append("current = %s")
        params.append(current)
    if error is not None:
        sets.append("error = %s")
        params.append(error)
    if pending is not None:
        sets.append("pending = %s")
        params.append(Json(pending))
    if not sets:
        return
    params.append(job_id)
    with _connect() as conn:
        conn.execute(
            f"UPDATE search_jobs SET {', '.join(sets)} WHERE id = %s", params
        )


if __name__ == "__main__":
    init_schema()
    print("Schema applied.")
    print(f"Total leads: {count_leads()}")
