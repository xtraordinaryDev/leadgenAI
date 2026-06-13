"""Website auditor.

Fetches each business's homepage and computes signals indicating how badly
the business needs a new website: reachability, HTTPS, mobile viewport meta,
DIY site-builder signatures, stale copyright year, contact form presence,
page weight, and load time.

Businesses with NO website at all get audit = {"no_website": True} -- those
are the hottest leads. A bad/broken site never crashes the auditor; errors
are recorded as signals themselves.
"""

import re
import time

import requests
from bs4 import BeautifulSoup

REQUEST_TIMEOUT = 10
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

# Substrings (lowercased) that identify common DIY site builders.
BUILDER_SIGNATURES = {
    "Wix": ["wix.com", "wixstatic.com", "wixsite.com", "x-wix-"],
    "Squarespace": ["squarespace.com", "squarespace-cdn.com", "static1.squarespace"],
    "GoDaddy": ["godaddy.com", "websitebuilder.godaddy", "wsimg.com", "godaddysites"],
    "WordPress": ["wp-content", "wp-includes", "wp-json"],
    "Weebly": ["weebly.com", "weeblycloud", "editmysite.com"],
}

COPYRIGHT_RE = re.compile(
    r"(?:©|&copy;|&#169;|copyright)\s*(?:\(c\)\s*)?(\d{4})(?:\s*[-–]\s*(\d{4}))?",
    re.IGNORECASE,
)


def _detect_builder(html_lower: str) -> str:
    for builder, signatures in BUILDER_SIGNATURES.items():
        if any(sig in html_lower for sig in signatures):
            return builder
    return "generic"


def _extract_copyright_year(html: str) -> int | None:
    """Find the most recent copyright year mentioned in the page."""
    years = []
    for match in COPYRIGHT_RE.finditer(html):
        for group in match.groups():
            if group:
                year = int(group)
                if 1990 <= year <= 2100:
                    years.append(year)
    return max(years) if years else None


def audit_website(url: str) -> dict:
    """Audit a single website URL and return a dict of signals."""
    audit: dict = {
        "url": url,
        "site_reachable": False,
        "https": url.lower().startswith("https://"),
        "has_mobile_viewport_meta": False,
        "detected_builder": None,
        "copyright_year": None,
        "title_tag": None,
        "has_contact_form": False,
        "page_size_kb": None,
        "load_time_seconds": None,
        "error": None,
    }

    try:
        start = time.time()
        response = requests.get(
            url,
            timeout=REQUEST_TIMEOUT,
            headers={"User-Agent": USER_AGENT},
            allow_redirects=True,
        )
        audit["load_time_seconds"] = round(time.time() - start, 2)
        audit["page_size_kb"] = round(len(response.content) / 1024, 1)
        # If we got redirected, report the security of the final URL.
        audit["https"] = response.url.lower().startswith("https://")

        if response.status_code >= 400:
            audit["error"] = f"HTTP {response.status_code}"
            return audit

        audit["site_reachable"] = True
        html = response.text
        html_lower = html.lower()

        soup = BeautifulSoup(html, "html.parser")

        title = soup.find("title")
        audit["title_tag"] = title.get_text(strip=True) if title else None

        viewport = soup.find("meta", attrs={"name": "viewport"})
        audit["has_mobile_viewport_meta"] = viewport is not None

        audit["has_contact_form"] = soup.find("form") is not None
        audit["detected_builder"] = _detect_builder(html_lower)
        audit["copyright_year"] = _extract_copyright_year(html)

    except requests.exceptions.SSLError:
        audit["error"] = "SSL certificate error"
    except requests.exceptions.Timeout:
        audit["error"] = f"Timed out after {REQUEST_TIMEOUT}s"
    except requests.exceptions.ConnectionError:
        audit["error"] = "Connection failed (site may be down)"
    except requests.exceptions.RequestException as exc:
        audit["error"] = f"Request failed: {exc.__class__.__name__}"
    except Exception as exc:  # absolute last resort -- never crash the pipeline
        audit["error"] = f"Unexpected error: {exc.__class__.__name__}: {exc}"

    return audit


def audit_business(business: dict) -> dict:
    """Audit one business dict (as returned by discovery.discover_businesses).

    Returns the audit dict. Businesses without a website get the hottest-lead
    marker: {"no_website": True}.
    """
    website = (business.get("website") or "").strip()
    if not website:
        return {"no_website": True}
    return audit_website(website)


def audit_businesses(businesses: list[dict], progress_callback=None) -> list[dict]:
    """Audit a list of businesses in place, attaching an 'audit' key to each.

    Args:
        businesses: list of business dicts.
        progress_callback: optional callable(index, total, business) for UIs.
    """
    total = len(businesses)
    for index, business in enumerate(businesses):
        business["audit"] = audit_business(business)
        if progress_callback:
            progress_callback(index + 1, total, business)
    return businesses


if __name__ == "__main__":
    import json
    import sys

    test_url = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    print(json.dumps(audit_website(test_url), indent=2))
