"""Business discovery via the Google Places API (New) Text Search endpoint.

Finds local businesses for an arbitrary niche + city query, e.g.
"physical therapy clinic in Tallahassee FL". Handles pagination via
nextPageToken to collect up to MAX_RESULTS businesses per search.
"""

import time

import requests

import config
import db

SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
MAX_RESULTS = 60
PAGE_SIZE = 20

# Hard ceiling on requests per single search, independent of the daily cap.
# Places returns at most 60 results over 3 pages; anything beyond that means
# the pagination loop is misbehaving and should stop rather than keep billing.
MAX_REQUESTS_PER_SEARCH = 3

# Comma-separated field mask of the place fields we need (plus the
# pagination token, which must be requested explicitly).
FIELD_MASK = ",".join(
    [
        "places.displayName",
        "places.formattedAddress",
        "places.nationalPhoneNumber",
        "places.websiteUri",
        "places.rating",
        "places.userRatingCount",
        "places.googleMapsUri",
        "nextPageToken",
    ]
)


def _parse_place(place: dict) -> dict:
    """Flatten one raw Places API result into a simple business dict."""
    return {
        "name": (place.get("displayName") or {}).get("text", ""),
        "address": place.get("formattedAddress", ""),
        "phone": place.get("nationalPhoneNumber", ""),
        "website": place.get("websiteUri", ""),
        "rating": place.get("rating"),
        "review_count": place.get("userRatingCount"),
        "maps_url": place.get("googleMapsUri", ""),
    }


def discover_businesses(niche: str, city: str, max_results: int = MAX_RESULTS) -> list[dict]:
    """Search Google Places for businesses in a niche + city.

    Args:
        niche: business vertical, e.g. "physical therapy clinic".
        city: location string, e.g. "Tallahassee FL".
        max_results: cap on total results (Places allows up to 60 via paging).

    Returns:
        List of business dicts with name, address, phone, website, rating,
        review_count and maps_url keys.

    Raises:
        RuntimeError: if the API key is missing or the API returns an error.
    """
    if not config.GOOGLE_PLACES_API_KEY:
        raise RuntimeError(
            "GOOGLE_PLACES_API_KEY is not set. Add it to your .env file."
        )

    query = f"{niche} in {city}"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": config.GOOGLE_PLACES_API_KEY,
        "X-Goog-FieldMask": FIELD_MASK,
    }

    businesses: list[dict] = []
    page_token: str | None = None
    requests_made = 0

    while len(businesses) < max_results and requests_made < MAX_REQUESTS_PER_SEARCH:
        body: dict = {
            "textQuery": query,
            "pageSize": min(PAGE_SIZE, max_results - len(businesses)),
        }
        if page_token:
            body["pageToken"] = page_token

        # Reserve against both caps BEFORE spending money on the request.
        # Monthly first: it guards the 1,000-request free tier, so hitting it
        # is the difference between a $0 bill and a real one. Raises
        # db.QuotaExceeded, which callers surface rather than retry.
        db.consume_quota(
            "places_requests", config.PLACES_MONTHLY_REQUEST_CAP, period="month"
        )
        db.consume_quota("places_requests", config.PLACES_DAILY_REQUEST_CAP)
        requests_made += 1

        response = requests.post(SEARCH_URL, headers=headers, json=body, timeout=30)
        if response.status_code != 200:
            raise RuntimeError(
                f"Places API error {response.status_code}: {response.text[:500]}"
            )

        data = response.json()
        for place in data.get("places", []):
            businesses.append(_parse_place(place))
            if len(businesses) >= max_results:
                break

        page_token = data.get("nextPageToken")
        if not page_token:
            break
        # Page tokens can take a moment to become valid on Google's side.
        time.sleep(1.5)

    return businesses


if __name__ == "__main__":
    import json
    import sys

    niche_arg = sys.argv[1] if len(sys.argv) > 1 else "physical therapy clinic"
    city_arg = sys.argv[2] if len(sys.argv) > 2 else "Tallahassee FL"
    results = discover_businesses(niche_arg, city_arg)
    print(json.dumps(results, indent=2))
    print(f"\nFound {len(results)} businesses for '{niche_arg}' in '{city_arg}'.")
