"""AI lead scorer.

Sends each business + its website audit to an Azure AI Foundry (Azure OpenAI)
deployment and gets back a 0-100 "needs a new website" score, the reasons,
the strongest pitch angle, and a ready-to-send personalized cold email.
"""

import json

from openai import AzureOpenAI

import config

SYSTEM_PROMPT = (
    "You are a lead-scoring engine for a web design agency. Given a local "
    "business and an audit of its current website, respond ONLY with JSON: "
    '{"score": 0-100 (100 = desperately needs a new website: no site, broken '
    "site, no mobile support, ancient copyright, DIY builder), "
    '"reasons": [2-4 short strings], '
    '"pitch_angle": one sentence on the strongest selling angle, '
    '"outreach_email": a short friendly 90-120 word cold email from '
    f"{config.SENDER_NAME} at {config.COMPANY_NAME} referencing the specific "
    "problems found, no placeholders left unfilled, ending with a soft call "
    "to action}"
)

_client: AzureOpenAI | None = None


def azure_configured() -> bool:
    return bool(
        config.AZURE_OPENAI_ENDPOINT
        and config.AZURE_OPENAI_API_KEY
        and config.AZURE_OPENAI_DEPLOYMENT
        and "your-resource-name" not in config.AZURE_OPENAI_ENDPOINT
        and config.AZURE_OPENAI_API_KEY != "your-azure-openai-api-key"
    )


def _get_client() -> AzureOpenAI:
    global _client
    if _client is None:
        if not azure_configured():
            raise RuntimeError("Azure OpenAI is not configured in .env")
        _client = AzureOpenAI(
            azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
            api_key=config.AZURE_OPENAI_API_KEY,
            api_version=config.AZURE_OPENAI_API_VERSION,
        )
    return _client


def _strip_markdown_fences(text: str) -> str:
    """Remove ```json ... ``` style fences the model may wrap around output."""
    text = text.strip()
    if text.startswith("```"):
        first_newline = text.find("\n")
        if first_newline != -1:
            text = text[first_newline + 1 :]
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3]
    return text.strip()


def _build_user_message(business: dict) -> str:
    payload = {
        "business": {
            "name": business.get("name"),
            "address": business.get("address"),
            "phone": business.get("phone"),
            "website": business.get("website") or None,
            "google_rating": business.get("rating"),
            "review_count": business.get("review_count"),
        },
        "website_audit": business.get("audit", {}),
    }
    return json.dumps(payload, indent=2)


def _fallback_result(error: str) -> dict:
    return {
        "score": 0,
        "reasons": [f"Scoring failed: {error}"],
        "pitch_angle": "",
        "outreach_email": "",
        "scoring_error": error,
    }


def heuristic_score(business: dict) -> dict:
    """Rule-based scoring used when Azure OpenAI is not configured.

    Produces the same shape as the AI scorer so the rest of the pipeline
    (and the UI) works identically -- including a templated outreach email.
    """
    audit = business.get("audit", {})
    name = business.get("name", "this business")
    score = 20
    reasons: list[str] = []
    problems: list[str] = []

    if audit.get("no_website"):
        score = 95
        reasons.append("No website at all — invisible to online searchers")
        problems.append("you don't have a website yet")
    else:
        if not audit.get("site_reachable"):
            score += 55
            err = audit.get("error") or "site unreachable"
            reasons.append(f"Website is down or broken ({err})")
            problems.append("your current website appears to be down")
        else:
            if not audit.get("has_mobile_viewport_meta"):
                score += 20
                reasons.append("Not mobile-friendly (no viewport meta tag)")
                problems.append("the site isn't optimized for phones")
            if not audit.get("https"):
                score += 15
                reasons.append("No HTTPS — browsers flag it as 'Not secure'")
                problems.append("browsers mark it as 'Not secure'")
            builder = audit.get("detected_builder")
            if builder and builder not in ("generic",):
                score += 12
                reasons.append(f"Built on a DIY platform ({builder})")
                problems.append(f"it's running on a DIY {builder} template")
            year = audit.get("copyright_year")
            if year and year < 2024:
                score += 12
                reasons.append(f"Copyright stuck in {year} — looks abandoned")
                problems.append(f"the footer still says {year}")
            load = audit.get("load_time_seconds")
            if load and load > 4:
                score += 10
                reasons.append(f"Slow load time ({load}s)")
                problems.append(f"it takes {load}s to load")
            if not audit.get("has_contact_form"):
                score += 6
                reasons.append("No contact form to capture inquiries")

    score = max(0, min(100, score))
    if not reasons:
        reasons.append("Website is in decent shape — lower-priority lead")

    problem_text = problems[0] if problems else "your online presence could be working harder for you"
    pitch_angle = (
        f"Lead with the most visible gap: {reasons[0].rstrip('.').lower()}."
    )
    email = (
        f"Hi,\n\n"
        f"I came across {name} while researching local businesses in your area, "
        f"and I noticed {problem_text}. With most customers finding businesses "
        f"on their phones these days, that usually means missed calls and "
        f"missed bookings.\n\n"
        f"I'm {config.SENDER_NAME} with {config.COMPANY_NAME} — we build fast, "
        f"modern, mobile-friendly websites for businesses like yours.\n\n"
        f"Would you be open to a quick 10-minute chat this week? I'd be happy "
        f"to share a free mockup of what an upgrade could look like.\n\n"
        f"Best,\n{config.SENDER_NAME}\n{config.COMPANY_NAME}"
    )
    return {
        "score": score,
        "reasons": reasons[:4],
        "pitch_angle": pitch_angle,
        "outreach_email": email,
        "scored_by": "heuristic",
    }


def score_business(business: dict) -> dict:
    """Score one business. Returns dict with score, reasons, pitch_angle,
    outreach_email. Falls back to rule-based scoring when Azure OpenAI is
    not configured; parse/API failures return a zero-score fallback so the
    pipeline never crashes."""
    if not azure_configured():
        return heuristic_score(business)
    client = _get_client()

    try:
        response = client.chat.completions.create(
            model=config.AZURE_OPENAI_DEPLOYMENT,
            temperature=0.4,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": _build_user_message(business)},
            ],
        )
        raw = response.choices[0].message.content or ""
    except Exception as exc:
        return _fallback_result(f"API error: {exc}")

    try:
        result = json.loads(_strip_markdown_fences(raw))
    except json.JSONDecodeError as exc:
        return _fallback_result(f"JSON parse error: {exc}. Raw: {raw[:200]}")

    # Normalize the fields so downstream code can rely on the shape.
    return {
        "score": max(0, min(100, int(result.get("score", 0)))),
        "reasons": [str(r) for r in result.get("reasons", [])],
        "pitch_angle": str(result.get("pitch_angle", "")),
        "outreach_email": str(result.get("outreach_email", "")),
    }


def score_businesses(businesses: list[dict], progress_callback=None) -> list[dict]:
    """Score a list of audited businesses in place, attaching a 'scoring' key.

    Args:
        businesses: list of business dicts (each must already have 'audit').
        progress_callback: optional callable(index, total, business) for UIs.
    """
    total = len(businesses)
    for index, business in enumerate(businesses):
        business["scoring"] = score_business(business)
        if progress_callback:
            progress_callback(index + 1, total, business)
    return businesses


if __name__ == "__main__":
    sample = {
        "name": "Sample PT Clinic",
        "address": "123 Main St, Tallahassee, FL",
        "phone": "(850) 555-0100",
        "website": "",
        "rating": 4.7,
        "review_count": 31,
        "audit": {"no_website": True},
    }
    print(json.dumps(score_business(sample), indent=2))
