"""SQLite persistence for leadgen-ai (multi-user SaaS edition).

Tables:
  users  -- registered accounts (email + salted PBKDF2 password hash)
  leads  -- every discovered + audited + scored lead, scoped to a user

Leads are deduplicated per user on a SHA-256 hash of (user_id + name +
address), so re-running the same search updates the existing row instead of
inserting duplicates while preserving any outreach status the user has set.
"""

import hashlib
import json
import sqlite3
from datetime import datetime, timezone

import config

STATUS_OPTIONS = ["new", "contacted", "replied", "won", "lost"]
SORTABLE_COLUMNS = {"score", "name", "created_at", "rating", "review_count", "city"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    name TEXT NOT NULL DEFAULT '',
    company TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    dedupe_hash TEXT NOT NULL UNIQUE,
    niche TEXT NOT NULL,
    city TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT '',
    name TEXT NOT NULL,
    address TEXT,
    phone TEXT,
    website TEXT,
    rating REAL,
    review_count INTEGER,
    maps_url TEXT,
    audit_json TEXT,
    score INTEGER,
    reasons_json TEXT,
    pitch_angle TEXT,
    outreach_email TEXT,
    status TEXT NOT NULL DEFAULT 'new',
    created_at TEXT NOT NULL
);

"""

INDEXES = """
CREATE INDEX IF NOT EXISTS idx_leads_user ON leads(user_id);
CREATE INDEX IF NOT EXISTS idx_leads_score ON leads(score);
"""

# Columns that may be missing on databases created by older versions.
_MIGRATIONS = [
    ("leads", "user_id", "INTEGER"),
    ("leads", "state", "TEXT NOT NULL DEFAULT ''"),
    ("leads", "contact_email", "TEXT NOT NULL DEFAULT ''"),
    ("leads", "emailed_at", "TEXT"),
]


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    existing = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(leads)").fetchall()
    }
    for table, column, decl in _MIGRATIONS:
        if column not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")
    conn.executescript(INDEXES)
    return conn


def _dedupe_hash(user_id: int | None, name: str, address: str) -> str:
    key = (
        f"{user_id or 0}|{(name or '').strip().lower()}|"
        f"{(address or '').strip().lower()}"
    )
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
def create_user(email: str, password_hash: str, name: str, company: str) -> dict:
    """Insert a new user. Raises ValueError if the email is taken."""
    with _connect() as conn:
        try:
            cursor = conn.execute(
                "INSERT INTO users (email, password_hash, name, company, created_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (email.strip().lower(), password_hash, name, company, _now()),
            )
        except sqlite3.IntegrityError:
            raise ValueError("An account with this email already exists.")
        return get_user_by_id(cursor.lastrowid)


def get_user_by_email(email: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email.strip().lower(),)
        ).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: int) -> dict | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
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
        conn.execute(
            """
            INSERT INTO leads (
                user_id, dedupe_hash, niche, city, state, name, address, phone,
                website, rating, review_count, maps_url, audit_json, score,
                reasons_json, pitch_angle, outreach_email, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'new', ?)
            ON CONFLICT(dedupe_hash) DO UPDATE SET
                niche = excluded.niche,
                city = excluded.city,
                state = excluded.state,
                phone = excluded.phone,
                website = excluded.website,
                rating = excluded.rating,
                review_count = excluded.review_count,
                maps_url = excluded.maps_url,
                audit_json = excluded.audit_json,
                score = excluded.score,
                reasons_json = excluded.reasons_json,
                pitch_angle = excluded.pitch_angle,
                outreach_email = excluded.outreach_email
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
                json.dumps(business.get("audit", {})),
                scoring.get("score"),
                json.dumps(scoring.get("reasons", [])),
                scoring.get("pitch_angle", ""),
                scoring.get("outreach_email", ""),
                _now(),
            ),
        )
        row = conn.execute(
            "SELECT id FROM leads WHERE dedupe_hash = ?", (dedupe,)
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
        clauses.append("user_id = ?")
        params.append(user_id)
    if min_score is not None:
        clauses.append("score >= ?")
        params.append(min_score)
    if statuses:
        clauses.append(f"status IN ({','.join('?' * len(statuses))})")
        params.extend(statuses)
    if niche:
        clauses.append("niche = ?")
        params.append(niche)
    if city:
        clauses.append("city = ?")
        params.append(city)
    if state:
        clauses.append("state = ?")
        params.append(state)
    if search:
        clauses.append(
            "(name LIKE ? OR address LIKE ? OR website LIKE ? OR phone LIKE ?)"
        )
        params.extend([f"%{search}%"] * 4)
    if no_website_only:
        clauses.append("(website IS NULL OR website = '')")
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    return where, params


def _row_to_lead(row: sqlite3.Row) -> dict:
    lead = dict(row)
    lead["audit"] = json.loads(lead.pop("audit_json") or "{}")
    lead["reasons"] = json.loads(lead.pop("reasons_json") or "[]")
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
        f"ORDER BY {sort_by} {direction}, name ASC"
    )
    if limit is not None:
        query += " LIMIT ? OFFSET ?"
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
        row = conn.execute(f"SELECT COUNT(*) AS n FROM leads{where}", params).fetchone()
    return row["n"]


def get_metrics(user_id: int | None = None) -> dict:
    """Aggregate stats for the dashboard header."""
    where, params = ("", [])
    if user_id is not None:
        where, params = " WHERE user_id = ?", [user_id]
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
        "avg_score": round(row["avg_score"] or 0, 1),
        "hot": row["hot"] or 0,
        "won": row["won"] or 0,
    }


def get_distinct_values(column: str, user_id: int | None = None) -> list[str]:
    """Distinct values for a filterable column (niche, city, state, status)."""
    if column not in ("niche", "city", "state", "status"):
        raise ValueError(f"Unsupported filter column: {column}")
    query = f"SELECT DISTINCT {column} FROM leads"
    params: list = []
    if user_id is not None:
        query += " WHERE user_id = ?"
        params.append(user_id)
    query += f" ORDER BY {column}"
    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()
    return [row[0] for row in rows if row[0]]


def update_status(lead_id: int, status: str, user_id: int | None = None) -> bool:
    """Update the outreach status of a lead. Returns True if a row changed."""
    if status not in STATUS_OPTIONS:
        raise ValueError(f"Invalid status '{status}'. Options: {STATUS_OPTIONS}")
    query = "UPDATE leads SET status = ? WHERE id = ?"
    params: list = [status, lead_id]
    if user_id is not None:
        query += " AND user_id = ?"
        params.append(user_id)
    with _connect() as conn:
        cursor = conn.execute(query, params)
        return cursor.rowcount > 0


def record_email_sent(lead_id: int, contact_email: str, user_id: int | None = None) -> None:
    """Store the recipient address and sent timestamp; advance status to
    'contacted' if the lead was still new."""
    query = (
        "UPDATE leads SET contact_email = ?, emailed_at = ?, "
        "status = CASE WHEN status = 'new' THEN 'contacted' ELSE status END "
        "WHERE id = ?"
    )
    params: list = [contact_email, _now(), lead_id]
    if user_id is not None:
        query += " AND user_id = ?"
        params.append(user_id)
    with _connect() as conn:
        conn.execute(query, params)


def get_lead(lead_id: int, user_id: int | None = None) -> dict | None:
    query = "SELECT * FROM leads WHERE id = ?"
    params: list = [lead_id]
    if user_id is not None:
        query += " AND user_id = ?"
        params.append(user_id)
    with _connect() as conn:
        row = conn.execute(query, params).fetchone()
    return _row_to_lead(row) if row else None


if __name__ == "__main__":
    print(f"Database: {config.DB_PATH}")
    print(f"Total leads: {count_leads()}")
