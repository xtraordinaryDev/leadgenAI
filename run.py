"""CLI entry point for the leadgen-ai pipeline.

Usage:
    python run.py --niche "physical therapy clinic" --city "Panama City FL"

Pipeline: discover -> audit -> score -> save, then print a summary table
sorted by score descending.
"""

import argparse

import auditor
import db
import discovery
import scorer


def run_pipeline(niche: str, city: str, max_results: int = 60) -> list[dict]:
    """Run the full discover -> audit -> score -> save pipeline."""
    print(f"[1/4] Discovering '{niche}' businesses in '{city}'...")
    businesses = discovery.discover_businesses(niche, city, max_results=max_results)
    print(f"      Found {len(businesses)} businesses.")

    if not businesses:
        return []

    print("[2/4] Auditing websites...")
    auditor.audit_businesses(
        businesses,
        progress_callback=lambda i, total, b: print(
            f"      ({i}/{total}) {b['name']}"
            + (" -- NO WEBSITE (hot lead!)" if b["audit"].get("no_website") else "")
        ),
    )

    print("[3/4] Scoring leads with Azure OpenAI...")
    scorer.score_businesses(
        businesses,
        progress_callback=lambda i, total, b: print(
            f"      ({i}/{total}) {b['name']}: score {b['scoring'].get('score')}"
        ),
    )

    print("[4/4] Saving to database...")
    db.save_leads(businesses, niche, city)
    print(f"      Saved {len(businesses)} leads to {db.config.DB_PATH}.")

    return businesses


def print_summary(businesses: list[dict]) -> None:
    """Print a summary table sorted by score descending."""
    if not businesses:
        print("\nNo businesses found.")
        return

    ranked = sorted(
        businesses, key=lambda b: b.get("scoring", {}).get("score", 0), reverse=True
    )

    name_w, site_w, pitch_w = 32, 30, 48
    header = (
        f"{'SCORE':>5}  {'NAME':<{name_w}}  {'WEBSITE':<{site_w}}  "
        f"{'PHONE':<16}  {'PITCH ANGLE':<{pitch_w}}"
    )
    print("\n" + "=" * len(header))
    print(header)
    print("=" * len(header))

    for business in ranked:
        scoring = business.get("scoring", {})
        website = business.get("website") or "-- NO WEBSITE --"
        pitch = scoring.get("pitch_angle", "")
        print(
            f"{scoring.get('score', 0):>5}  "
            f"{business.get('name', '')[:name_w]:<{name_w}}  "
            f"{website[:site_w]:<{site_w}}  "
            f"{(business.get('phone') or '')[:16]:<16}  "
            f"{pitch[:pitch_w]:<{pitch_w}}"
        )

    print("=" * len(header))
    no_site = sum(1 for b in ranked if b.get("audit", {}).get("no_website"))
    scores = [b.get("scoring", {}).get("score", 0) for b in ranked]
    avg = sum(scores) / len(scores) if scores else 0
    print(
        f"Total: {len(ranked)} leads | No website: {no_site} | "
        f"Average score: {avg:.1f}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="leadgen-ai: find local businesses that need a new website."
    )
    parser.add_argument(
        "--niche",
        required=True,
        help='Business vertical, e.g. "physical therapy clinic"',
    )
    parser.add_argument(
        "--city", required=True, help='Location, e.g. "Panama City FL"'
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=60,
        help="Max businesses to fetch (default 60, the Places API cap)",
    )
    args = parser.parse_args()

    businesses = run_pipeline(args.niche, args.city, max_results=args.max_results)
    print_summary(businesses)


if __name__ == "__main__":
    main()
