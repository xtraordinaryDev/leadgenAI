import { useCallback, useEffect, useMemo, useState } from "react";
import { api, downloadCsv } from "../api";
import { useAuth } from "../AuthContext";
import Logo from "../components/Logo";
import SearchPanel from "../components/SearchPanel";
import LeadCard from "../components/LeadCard";

const DEFAULT_FILTERS = {
  q: "",
  minScore: 0,
  status: "",
  niche: "",
  city: "",
  noWebsite: false,
  sortBy: "score",
  sortDir: "desc",
};

const SCORE_OPTIONS = [
  { value: 0, label: "Any score" },
  { value: 50, label: "Score 50+" },
  { value: 70, label: "Score 70+" },
  { value: 80, label: "Score 80+ (hot)" },
  { value: 90, label: "Score 90+" },
];

export default function Dashboard() {
  const { user, logout } = useAuth();
  const [meta, setMeta] = useState(null);
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [debouncedQ, setDebouncedQ] = useState("");
  const [page, setPage] = useState(1);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.meta().then(setMeta).catch(() => {});
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedQ(filters.q), 350);
    return () => clearTimeout(timer);
  }, [filters.q]);

  const queryParams = useMemo(
    () => ({
      min_score: filters.minScore,
      statuses: filters.status,
      niche: filters.niche,
      city: filters.city,
      q: debouncedQ,
      no_website: filters.noWebsite,
      sort_by: filters.sortBy,
      sort_dir: filters.sortDir,
      page,
      page_size: 25,
    }),
    [filters, debouncedQ, page]
  );

  const refresh = useCallback(() => {
    setLoading(true);
    api
      .leads(queryParams)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [queryParams]);

  useEffect(refresh, [refresh]);

  const setFilter = (key, value) => {
    setFilters((f) => ({ ...f, [key]: value }));
    setPage(1);
  };

  const filtersActive =
    filters.q ||
    filters.minScore > 0 ||
    filters.status ||
    filters.niche ||
    filters.city ||
    filters.noWebsite;

  const metrics = data?.metrics;
  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;
  const statuses = meta?.statuses || [];
  // Only surface niche/city refinement when the pipeline spans multiple markets.
  const nicheFacets = data?.facets?.niches || [];
  const cityFacets = data?.facets?.cities || [];

  return (
    <>
      <nav className="nav">
        <Logo to="/dashboard" />
        <div className="user-chip">
          <div className="info" style={{ textAlign: "right" }}>
            <div className="n">{user.name || user.email}</div>
            <div className="c">{user.company || "—"}</div>
          </div>
          <div className="avatar">{(user.name || user.email)[0].toUpperCase()}</div>
          <button className="btn btn-ghost btn-sm" onClick={logout}>
            Log out
          </button>
        </div>
      </nav>

      <div className="dash">
        <aside>
          <SearchPanel meta={meta} onComplete={refresh} />
        </aside>

        <main>
          {meta && !meta.ai_scoring && (
            <div className="notice">
              ⚡ Scoring is in <b>rule-based mode</b>. Add your Azure OpenAI keys
              to <b>.env</b> for AI scores and fully personalized outreach.
            </div>
          )}

          {metrics && (
            <div className="metrics">
              <div className="card metric">
                <div className="label">Total Leads</div>
                <div className="value">{metrics.total}</div>
              </div>
              <div className="card metric">
                <div className="label">No Website</div>
                <div className="value rose">{metrics.no_website}</div>
              </div>
              <div className="card metric">
                <div className="label">Avg Score</div>
                <div className="value amber">{metrics.avg_score}</div>
              </div>
              <div className="card metric">
                <div className="label">Hot (80+)</div>
                <div className="value">{metrics.hot}</div>
              </div>
              <div className="card metric">
                <div className="label">Won</div>
                <div className="value green">{metrics.won}</div>
              </div>
            </div>
          )}

          <div className="card filterbar">
            <div className="filterbar-row">
              <input
                className="input search-input"
                placeholder="Search name, address, phone, website…"
                value={filters.q}
                onChange={(e) => setFilter("q", e.target.value)}
              />
              {nicheFacets.length > 1 && (
                <div className="select-wrap">
                  <select
                    className="select"
                    value={filters.niche}
                    onChange={(e) => setFilter("niche", e.target.value)}
                  >
                    <option value="">All niches</option>
                    {nicheFacets.map((n) => (
                      <option key={n} value={n}>
                        {n}
                      </option>
                    ))}
                  </select>
                </div>
              )}
              {cityFacets.length > 1 && (
                <div className="select-wrap">
                  <select
                    className="select"
                    value={filters.city}
                    onChange={(e) => setFilter("city", e.target.value)}
                  >
                    <option value="">All cities</option>
                    {cityFacets.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>
              )}
              <div className="select-wrap">
                <select
                  className="select"
                  value={filters.minScore}
                  onChange={(e) => setFilter("minScore", Number(e.target.value))}
                >
                  {SCORE_OPTIONS.map((o) => (
                    <option key={o.value} value={o.value}>
                      {o.label}
                    </option>
                  ))}
                </select>
              </div>
              <button
                className={`chip-toggle ${filters.noWebsite ? "on" : ""}`}
                onClick={() => setFilter("noWebsite", !filters.noWebsite)}
              >
                🔥 No website
              </button>
              <div className="spacer" />
              <div className="select-wrap">
                <select
                  className="select"
                  value={`${filters.sortBy}:${filters.sortDir}`}
                  onChange={(e) => {
                    const [sortBy, sortDir] = e.target.value.split(":");
                    setFilters((f) => ({ ...f, sortBy, sortDir }));
                    setPage(1);
                  }}
                >
                  <option value="score:desc">Hottest first</option>
                  <option value="score:asc">Coolest first</option>
                  <option value="created_at:desc">Newest first</option>
                  <option value="name:asc">Name A → Z</option>
                  <option value="rating:desc">Best rated</option>
                  <option value="review_count:desc">Most reviews</option>
                </select>
              </div>
              <button
                className="btn btn-ghost btn-sm"
                onClick={() =>
                  downloadCsv({
                    min_score: filters.minScore,
                    statuses: filters.status,
                    niche: filters.niche,
                    city: filters.city,
                    q: debouncedQ,
                    no_website: filters.noWebsite,
                  })
                }
              >
                ⬇ Export CSV
              </button>
            </div>

            <div className="filterbar-row">
              <div className="seg">
                <button
                  className={filters.status === "" ? "on" : ""}
                  onClick={() => setFilter("status", "")}
                >
                  All
                </button>
                {statuses.map((s) => (
                  <button
                    key={s}
                    className={filters.status === s ? "on" : ""}
                    onClick={() => setFilter("status", s)}
                  >
                    {s}
                  </button>
                ))}
              </div>
              <div className="spacer" />
              <span className="lead-count">
                {data ? `${data.total} lead${data.total === 1 ? "" : "s"}` : ""}
              </span>
              {filtersActive && (
                <button
                  className="link-btn"
                  onClick={() => {
                    setFilters(DEFAULT_FILTERS);
                    setPage(1);
                  }}
                >
                  Clear filters
                </button>
              )}
            </div>
          </div>

          {loading && !data ? (
            <div className="page-loading" style={{ minHeight: 300 }}>
              <div className="spinner dark" /> Loading leads…
            </div>
          ) : data && data.leads.length === 0 ? (
            <div className="empty card">
              <div className="big">🎯</div>
              <h3>{filtersActive ? "No leads match these filters" : "No leads yet"}</h3>
              <p>
                {filtersActive
                  ? "Try clearing the filters above, or run a new search from the panel on the left."
                  : "Run your first search from the panel on the left — pick a state, a city, and a niche, and X-traordinary LeadGen will build your call list."}
              </p>
            </div>
          ) : (
            <>
              <div className="lead-list">
                {data?.leads.map((lead) => (
                  <LeadCard
                    key={lead.id}
                    lead={lead}
                    statuses={statuses}
                    emailEnabled={!!meta?.email_enabled}
                    onStatusChange={refresh}
                  />
                ))}
              </div>
              {totalPages > 1 && (
                <div className="pagination">
                  <button
                    className="btn btn-ghost btn-sm"
                    disabled={page <= 1}
                    onClick={() => setPage(page - 1)}
                  >
                    ← Prev
                  </button>
                  <span>
                    Page {page} of {totalPages}
                  </span>
                  <button
                    className="btn btn-ghost btn-sm"
                    disabled={page >= totalPages}
                    onClick={() => setPage(page + 1)}
                  >
                    Next →
                  </button>
                </div>
              )}
            </>
          )}
        </main>
      </div>
    </>
  );
}
