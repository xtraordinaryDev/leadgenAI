"""Streamlit dashboard for leadgen-ai.

Run with:
    streamlit run app.py
"""

import html
import json

import pandas as pd
import streamlit as st

import auditor
import config
import db
import discovery
import scorer

st.set_page_config(page_title=config.APP_TITLE, page_icon="🎯", layout="wide")

# ---------------------------------------------------------------------------
# Global styles
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stApp, p, div, span, label, input, textarea {
    font-family: 'Inter', -apple-system, 'Segoe UI', sans-serif;
}

.stApp {
    background:
        radial-gradient(900px 420px at 85% -10%, rgba(129, 140, 248, 0.16), transparent 60%),
        radial-gradient(700px 380px at 0% 0%, rgba(34, 211, 238, 0.10), transparent 55%),
        #0b1120;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #111a2e 0%, #0d1426 100%);
    border-right: 1px solid rgba(148, 163, 184, 0.12);
}

/* ---- Hero header ---- */
.lg-hero {
    border-radius: 18px;
    padding: 1.6rem 2rem;
    margin-bottom: 1.2rem;
    background: linear-gradient(120deg, rgba(99, 102, 241, 0.28) 0%, rgba(56, 189, 248, 0.14) 55%, rgba(16, 24, 43, 0.4) 100%);
    border: 1px solid rgba(129, 140, 248, 0.35);
    box-shadow: 0 18px 48px rgba(2, 6, 23, 0.55);
}
.lg-hero h1 {
    margin: 0;
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    background: linear-gradient(90deg, #e0e7ff 0%, #a5b4fc 50%, #67e8f9 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.lg-hero p {
    margin: 0.35rem 0 0 0;
    color: #94a3b8;
    font-size: 0.95rem;
}

/* ---- Metric cards ---- */
.lg-metric {
    border-radius: 14px;
    padding: 1.05rem 1.3rem;
    background: rgba(20, 28, 48, 0.85);
    border: 1px solid rgba(148, 163, 184, 0.14);
    box-shadow: 0 8px 24px rgba(2, 6, 23, 0.35);
    height: 100%;
}
.lg-metric .label {
    font-size: 0.74rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #94a3b8;
    margin-bottom: 0.3rem;
}
.lg-metric .value {
    font-size: 1.9rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: #f1f5f9;
    line-height: 1.1;
}
.lg-metric .sub { font-size: 0.78rem; color: #64748b; margin-top: 0.25rem; }
.lg-metric.hot { border-color: rgba(251, 113, 133, 0.4); }
.lg-metric.hot .value { color: #fb7185; }
.lg-metric.accent .value {
    background: linear-gradient(90deg, #a5b4fc, #67e8f9);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

/* ---- Badges & pills ---- */
.lg-badge {
    display: inline-block;
    padding: 0.18rem 0.65rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.03em;
}
.lg-badge.hot    { background: rgba(244, 63, 94, 0.18);  color: #fda4af; border: 1px solid rgba(244, 63, 94, 0.45); }
.lg-badge.warm   { background: rgba(251, 146, 60, 0.16); color: #fdba74; border: 1px solid rgba(251, 146, 60, 0.45); }
.lg-badge.cool   { background: rgba(56, 189, 248, 0.14); color: #7dd3fc; border: 1px solid rgba(56, 189, 248, 0.4); }
.lg-badge.nosite { background: rgba(244, 63, 94, 0.22);  color: #fecdd3; border: 1px solid rgba(244, 63, 94, 0.55); }

.lg-pill {
    display: inline-block;
    padding: 0.14rem 0.6rem;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 600;
    text-transform: capitalize;
}
.lg-pill.new       { background: rgba(148, 163, 184, 0.16); color: #cbd5e1; }
.lg-pill.contacted { background: rgba(129, 140, 248, 0.18); color: #c7d2fe; }
.lg-pill.replied   { background: rgba(45, 212, 191, 0.16);  color: #99f6e4; }
.lg-pill.won       { background: rgba(74, 222, 128, 0.18);  color: #bbf7d0; }
.lg-pill.lost      { background: rgba(244, 63, 94, 0.14);   color: #fda4af; }

/* ---- Expanders as cards ---- */
[data-testid="stExpander"] {
    background: rgba(20, 28, 48, 0.75);
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-radius: 14px;
    margin-bottom: 0.55rem;
    overflow: hidden;
}
[data-testid="stExpander"]:hover { border-color: rgba(129, 140, 248, 0.45); }
[data-testid="stExpander"] summary { padding: 0.8rem 1rem; }
[data-testid="stExpander"] summary p { font-weight: 600; }

/* ---- Buttons ---- */
.stButton > button[kind="primary"], [data-testid="stBaseButton-primary"] {
    background: linear-gradient(90deg, #6366f1 0%, #38bdf8 100%);
    border: none;
    font-weight: 700;
    border-radius: 10px;
    box-shadow: 0 8px 22px rgba(99, 102, 241, 0.35);
}
[data-testid="stDownloadButton"] > button {
    border-radius: 10px;
    border: 1px solid rgba(129, 140, 248, 0.5);
    font-weight: 600;
}

/* ---- Section headings ---- */
.lg-section {
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #818cf8;
    margin: 1.4rem 0 0.6rem 0;
}

[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
    letter-spacing: -0.01em;
}
</style>
""",
    unsafe_allow_html=True,
)


def score_badge(score: int | None, no_website: bool) -> str:
    score = score or 0
    if no_website:
        return f'<span class="lg-badge nosite">🔥 {score} · NO WEBSITE</span>'
    if score >= 80:
        return f'<span class="lg-badge hot">🔥 {score} · Hot</span>'
    if score >= 60:
        return f'<span class="lg-badge warm">{score} · Warm</span>'
    return f'<span class="lg-badge cool">{score} · Cool</span>'


def status_pill(status: str) -> str:
    return f'<span class="lg-pill {html.escape(status)}">{html.escape(status)}</span>'


# ---------------------------------------------------------------------------
# Hero header
# ---------------------------------------------------------------------------
st.markdown(
    f"""
<div class="lg-hero">
    <h1>🎯 {html.escape(config.APP_TITLE)}</h1>
    <p>Find local businesses with weak or missing websites, score them with AI,
    and get a ready-to-send pitch — for any niche, in any city.</p>
</div>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Sidebar: run the pipeline
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🔍 Find New Leads")
    st.caption("Works for any local-business vertical.")
    niche_input = st.text_input(
        "Niche", value="physical therapy clinic", placeholder="e.g. roofing contractor"
    )
    city_input = st.text_input(
        "City", value="Tallahassee FL", placeholder="e.g. Panama City FL"
    )
    run_clicked = st.button("✨ Find Leads", type="primary", use_container_width=True)

if run_clicked:
    niche = niche_input.strip()
    city = city_input.strip()
    if not niche or not city:
        st.sidebar.error("Please enter both a niche and a city.")
    else:
        progress = st.progress(0.0, text="Discovering businesses...")
        try:
            businesses = discovery.discover_businesses(niche, city)
            total = len(businesses)
            if total == 0:
                progress.empty()
                st.warning(f"No businesses found for '{niche}' in '{city}'.")
            else:
                # Discovery = 10%, auditing = 10-50%, scoring = 50-95%.
                progress.progress(0.1, text=f"Found {total} businesses. Auditing...")
                auditor.audit_businesses(
                    businesses,
                    progress_callback=lambda i, t, b: progress.progress(
                        0.1 + 0.4 * (i / t), text=f"Auditing {i}/{t}: {b['name']}"
                    ),
                )
                scorer.score_businesses(
                    businesses,
                    progress_callback=lambda i, t, b: progress.progress(
                        0.5 + 0.45 * (i / t), text=f"Scoring {i}/{t}: {b['name']}"
                    ),
                )
                progress.progress(0.95, text="Saving leads...")
                db.save_leads(businesses, niche, city)
                progress.progress(1.0, text="Done!")
                st.toast(f"{total} leads saved for '{niche}' in '{city}'", icon="✅")
                st.success(
                    f"Pipeline complete: {total} leads saved for '{niche}' in '{city}'."
                )
        except Exception as exc:
            progress.empty()
            st.error(f"Pipeline failed: {exc}")


# ---------------------------------------------------------------------------
# Sidebar: filters
# ---------------------------------------------------------------------------
st.sidebar.divider()
st.sidebar.markdown("## 🎛️ Filters")

min_score = st.sidebar.slider("Min score", 0, 100, 0)
status_filter = st.sidebar.multiselect(
    "Status", options=db.STATUS_OPTIONS, default=db.STATUS_OPTIONS
)
niche_options = db.get_distinct_values("niche")
city_options = db.get_distinct_values("city")
niche_filter = st.sidebar.selectbox("Niche", options=["All"] + niche_options)
city_filter = st.sidebar.selectbox("City", options=["All"] + city_options)

leads = db.get_leads(
    min_score=min_score,
    statuses=status_filter or None,
    niche=None if niche_filter == "All" else niche_filter,
    city=None if city_filter == "All" else city_filter,
)


# ---------------------------------------------------------------------------
# Summary metric cards
# ---------------------------------------------------------------------------
no_website_count = sum(1 for lead in leads if lead["audit"].get("no_website"))
scores = [lead["score"] for lead in leads if lead["score"] is not None]
avg_score = sum(scores) / len(scores) if scores else 0.0
hot_count = sum(1 for s in scores if s >= 80)

m1, m2, m3, m4 = st.columns(4)
m1.markdown(
    f'<div class="lg-metric"><div class="label">Total Leads</div>'
    f'<div class="value">{len(leads)}</div>'
    f'<div class="sub">matching current filters</div></div>',
    unsafe_allow_html=True,
)
m2.markdown(
    f'<div class="lg-metric hot"><div class="label">No Website</div>'
    f'<div class="value">{no_website_count}</div>'
    f'<div class="sub">hottest prospects 🔥</div></div>',
    unsafe_allow_html=True,
)
m3.markdown(
    f'<div class="lg-metric accent"><div class="label">Average Score</div>'
    f'<div class="value">{avg_score:.1f}</div>'
    f'<div class="sub">out of 100</div></div>',
    unsafe_allow_html=True,
)
m4.markdown(
    f'<div class="lg-metric"><div class="label">Hot Leads (80+)</div>'
    f'<div class="value">{hot_count}</div>'
    f'<div class="sub">ready for outreach</div></div>',
    unsafe_allow_html=True,
)

if not leads:
    st.markdown("<br>", unsafe_allow_html=True)
    st.info("No leads yet. Use the sidebar to find leads in any niche and city.")
    st.stop()


# ---------------------------------------------------------------------------
# Leads table + CSV export
# ---------------------------------------------------------------------------
st.markdown('<div class="lg-section">📋 Lead Pipeline</div>', unsafe_allow_html=True)

table_df = pd.DataFrame(
    [
        {
            "Score": lead["score"] or 0,
            "Name": lead["name"],
            "Niche": lead["niche"],
            "City": lead["city"],
            "Website": lead["website"] or "",
            "Phone": lead["phone"],
            "Rating": lead["rating"],
            "Reviews": lead["review_count"],
            "Status": lead["status"],
        }
        for lead in leads
    ]
)
st.dataframe(
    table_df,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Score": st.column_config.ProgressColumn(
            "Score", min_value=0, max_value=100, format="%d"
        ),
        "Website": st.column_config.LinkColumn("Website", display_text=None),
        "Rating": st.column_config.NumberColumn("Rating", format="%.1f ⭐"),
    },
)

export_df = pd.DataFrame(
    [
        {
            **{k: v for k, v in lead.items() if k not in ("audit", "reasons")},
            "audit_json": json.dumps(lead["audit"]),
            "reasons": "; ".join(lead["reasons"]),
        }
        for lead in leads
    ]
)
st.download_button(
    "⬇️ Export CSV",
    data=export_df.to_csv(index=False).encode("utf-8"),
    file_name="leads.csv",
    mime="text/csv",
)


# ---------------------------------------------------------------------------
# Expandable lead detail cards
# ---------------------------------------------------------------------------
st.markdown('<div class="lg-section">🗂️ Lead Details</div>', unsafe_allow_html=True)

for lead in leads:
    no_site = bool(lead["audit"].get("no_website"))
    website_label = lead["website"] or "no website"
    title = f"{lead['name']}  ·  {website_label}  ·  {lead['score'] or 0}/100  ·  {lead['status']}"

    with st.expander(title):
        st.markdown(
            f"{score_badge(lead['score'], no_site)} &nbsp; {status_pill(lead['status'])}",
            unsafe_allow_html=True,
        )
        st.markdown("")

        left, right = st.columns([1, 1], gap="large")

        with left:
            st.markdown(f"**📍 Address:** {lead['address'] or '—'}")
            st.markdown(f"**📞 Phone:** {lead['phone'] or '—'}")
            if lead["website"]:
                st.markdown(f"**🌐 Website:** [{lead['website']}]({lead['website']})")
            else:
                st.markdown("**🌐 Website:** 🔥 none — hottest kind of lead")
            if lead["maps_url"]:
                st.markdown(f"**🗺️ Google Maps:** [open listing]({lead['maps_url']})")
            rating = f"{lead['rating']} ⭐" if lead["rating"] is not None else "—"
            st.markdown(f"**Rating:** {rating} ({lead['review_count'] or 0} reviews)")

            st.markdown("**Why this lead scored high:**")
            if lead["reasons"]:
                for reason in lead["reasons"]:
                    st.markdown(f"- {reason}")
            else:
                st.markdown("- —")

            if lead["pitch_angle"]:
                st.info(f"💡 **Pitch angle:** {lead['pitch_angle']}")

            with st.popover("🔬 Full audit details"):
                st.json(lead["audit"])

        with right:
            st.text_area(
                "✉️ Outreach email (copy & send)",
                value=lead["outreach_email"] or "",
                height=260,
                key=f"email_{lead['id']}",
            )
            new_status = st.selectbox(
                "Update status",
                options=db.STATUS_OPTIONS,
                index=db.STATUS_OPTIONS.index(lead["status"]),
                key=f"status_{lead['id']}",
            )
            if new_status != lead["status"]:
                db.update_status(lead["id"], new_status)
                st.toast(f"{lead['name']} → {new_status}", icon="🔄")
                st.rerun()
