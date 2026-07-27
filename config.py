"""Central configuration for leadgen-ai.

Everything brandable/resellable lives here and is loaded from .env so the
tool can be white-labeled for any agency. The niche and city are NEVER
configured here -- they are always runtime parameters passed through the
pipeline, so the tool works for any local-business vertical.
"""

import os

from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Branding (white-label / reseller settings)
# ---------------------------------------------------------------------------
APP_TITLE = os.getenv("APP_TITLE", "LeadGen AI")
SENDER_NAME = os.getenv("SENDER_NAME", "Alex")
COMPANY_NAME = os.getenv("COMPANY_NAME", "Your Web Design Co")

# ---------------------------------------------------------------------------
# Google Places API (New)
# ---------------------------------------------------------------------------
GOOGLE_PLACES_API_KEY = os.getenv("GOOGLE_PLACES_API_KEY", "")

# ---------------------------------------------------------------------------
# Spend guardrails
#
# Places Text Search is billed PER REQUEST, not per result. Our field mask asks
# for nationalPhoneNumber / websiteUri / rating / userRatingCount, which are all
# Enterprise-tier fields -- and a single Enterprise field bills the whole
# request at the Enterprise SKU: 1,000 free requests per MONTH, then $35/1,000.
#
# So the monthly cap is the one that matters; it defaults to exactly the free
# allowance, meaning a default deployment cannot generate a Google bill at all.
# The daily cap is burst protection so one bad afternoon can't eat the month.
#
# Mirror these with a quota on the Places API in the Google Cloud Console --
# that is the only limit that still holds if the key leaks and is used
# outside this app.
# ---------------------------------------------------------------------------
PLACES_MONTHLY_REQUEST_CAP = int(os.getenv("PLACES_MONTHLY_REQUEST_CAP", "1000"))
PLACES_DAILY_REQUEST_CAP = int(os.getenv("PLACES_DAILY_REQUEST_CAP", "100"))
USER_DAILY_SEARCH_CAP = int(os.getenv("USER_DAILY_SEARCH_CAP", "10"))

# ---------------------------------------------------------------------------
# Azure AI Foundry (Azure OpenAI)
# ---------------------------------------------------------------------------
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT", "")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-06-01")

# ---------------------------------------------------------------------------
# Resend (outbound email)
# ---------------------------------------------------------------------------
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
RESEND_FROM_EMAIL = os.getenv("RESEND_FROM_EMAIL", "onboarding@resend.dev")

# ---------------------------------------------------------------------------
# Storage — Supabase Postgres (transaction pooler URL, port 6543)
# ---------------------------------------------------------------------------
DATABASE_URL = os.getenv("DATABASE_URL", "")
