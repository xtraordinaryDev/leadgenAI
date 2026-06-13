# LeadGen AI

A sellable SaaS for AI lead generation, built for web design businesses. Users pick a **state → city → business niche**, and LeadGen AI:

1. **Discovers** local businesses via the Google Places API (New) Text Search (up to 60 per search).
2. **Audits** each business's website: reachability, HTTPS, mobile viewport, DIY builder detection (Wix / Squarespace / GoDaddy / WordPress / Weebly), stale copyright year, contact form, page weight, load time. Businesses with **no website at all** are flagged as the hottest leads.
3. **Scores** each lead 0–100 with Azure AI Foundry (Azure OpenAI) — or a built-in rule-based engine when Azure isn't configured — including reasons, the strongest pitch angle, and a personalized cold email.
4. **Tracks** the pipeline per user account: new → contacted → replied → won / lost.

## Architecture

| Layer | Tech | Files |
|---|---|---|
| Frontend | React 18 + Vite SPA (landing page, login/register, dashboard) | `frontend/` |
| API | FastAPI + JWT auth | `server.py`, `auth.py` |
| Pipeline | Python modules | `discovery.py`, `auditor.py`, `scorer.py` |
| Data | SQLite (multi-user, per-user leads) | `db.py`, `leads.db` |
| Metadata | 51 states, 700+ cities, 100+ niche categories | `meta_data.py` |
| Config | Branding + keys from `.env` | `config.py` |

The original Streamlit dashboard (`app.py`) and CLI (`run.py`) still work for single-user use.

## Setup

### 1. Google Cloud — Places API (New) key

1. Go to [Google Cloud Console](https://console.cloud.google.com/), create/select a project, enable billing.
2. **APIs & Services → Library** → enable **"Places API (New)"** (the *New* one, not legacy).
3. **APIs & Services → Credentials → Create Credentials → API key**, restrict it to Places API (New).
4. Put it in `.env` as `GOOGLE_PLACES_API_KEY`.

### 2. Azure AI Foundry — model deployment (optional but recommended)

1. Create an **Azure OpenAI** resource in the [Azure portal](https://portal.azure.com/).
2. In [Azure AI Foundry](https://ai.azure.com/) → **Deployments → Deploy model** → deploy a chat model (e.g. `gpt-4o-mini`). Note the deployment name.
3. Copy into `.env`: endpoint → `AZURE_OPENAI_ENDPOINT`, key → `AZURE_OPENAI_API_KEY`, deployment name → `AZURE_OPENAI_DEPLOYMENT`, and an `AZURE_OPENAI_API_VERSION` (e.g. `2024-06-01`).

Without Azure keys the app still works — scoring falls back to a transparent rule-based engine with templated outreach emails.

### 3. Install & run

```bash
# Backend
pip install -r requirements.txt
copy .env.example .env        # then fill in your keys (cp on macOS/Linux)

# Frontend
cd frontend
npm install
npm run build                 # production build served by the backend
cd ..

# Run everything from one process
python -m uvicorn server:app --port 8000
```

Open **http://localhost:8000** — landing page, registration, and dashboard all served from the single FastAPI process.

### Development mode (hot reload)

```bash
# Terminal 1 - API
python -m uvicorn server:app --port 8000 --reload

# Terminal 2 - frontend with hot module reload (proxies /api to :8000)
cd frontend && npm run dev    # open http://localhost:5173
```

## Using it

1. **Register** an account (each user gets their own private lead database).
2. In the dashboard sidebar pick a **state**, a **city** within it (or type a custom one), and a **niche** from 100+ curated categories (or type a custom one).
3. Click **Find Leads** — a progress bar tracks discovery → audits → scoring.
4. Work the list: filter by min score / status / niche / city / "no website only", full-text search, sort by score/rating/reviews/date, expand a lead for the audit breakdown, pitch angle, and copy-ready outreach email, update its status, and **Export CSV**.

Two example markets to show the flexibility — same tool, zero code changes:

- *physical therapy clinic* in Tallahassee, FL
- *roofing contractor* in Knoxville, TN

## White-labeling / reselling

All branding lives in `.env`: `APP_TITLE`, `SENDER_NAME`, `COMPANY_NAME` (used in generated outreach emails). The landing page pricing tiers in `frontend/src/pages/Landing.jsx` are plain JSX — edit them to match your offer. Set a strong `JWT_SECRET` in production.

## Notes

- Leads are deduplicated per user on name + address; re-running a search refreshes audit/score data but preserves the status you've set.
- Broken sites never crash the pipeline — errors are recorded as audit signals (and usually raise the score).
- `.env`, `leads.db`, `node_modules/`, and `frontend/dist/` are gitignored.
