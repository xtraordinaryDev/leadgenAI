import { useEffect, useRef, useState } from "react";
import { api } from "../api";

const CUSTOM = "__custom__";

export default function SearchPanel({ meta, onComplete }) {
  const [stateCode, setStateCode] = useState("FL");
  const [city, setCity] = useState("");
  const [customCity, setCustomCity] = useState("");
  const [niche, setNiche] = useState("");
  const [customNiche, setCustomNiche] = useState("");
  const [maxResults, setMaxResults] = useState(20);
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");
  const pollRef = useRef(null);

  const states = meta?.states || [];
  const selectedState = states.find((s) => s.code === stateCode);
  const cities = selectedState?.cities || [];

  useEffect(() => {
    setCity(cities[0] || "");
  }, [stateCode]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => () => clearInterval(pollRef.current), []);

  const effectiveCity = city === CUSTOM ? customCity.trim() : city;
  const effectiveNiche = niche === CUSTOM ? customNiche.trim() : niche;
  const running = job && !job.done;

  const start = async () => {
    setError("");
    if (!effectiveNiche) return setError("Pick a niche (or type a custom one).");
    if (!effectiveCity) return setError("Pick a city (or type a custom one).");
    try {
      const { job_id } = await api.startSearch({
        niche: effectiveNiche,
        city: effectiveCity,
        state: stateCode,
        max_results: maxResults,
      });
      setJob({ id: job_id, progress: 0, message: "Starting search…", done: false });
      pollRef.current = setInterval(async () => {
        try {
          const status = await api.searchStatus(job_id);
          setJob(status);
          if (status.done) {
            clearInterval(pollRef.current);
            onComplete?.(status);
          }
        } catch {
          clearInterval(pollRef.current);
        }
      }, 1500);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="card side-card">
      <h3>Find new leads</h3>
      <div className="side-sub">Pick a market — any niche, any city in the US.</div>
      {error && <div className="error-box">{error}</div>}

      <div className="field">
        <label>State</label>
        <div className="select-wrap">
          <select
            className="select"
            value={stateCode}
            onChange={(e) => setStateCode(e.target.value)}
            disabled={running}
          >
            {states.map((s) => (
              <option key={s.code} value={s.code}>
                {s.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="field">
        <label>City</label>
        <div className="select-wrap">
          <select
            className="select"
            value={city}
            onChange={(e) => setCity(e.target.value)}
            disabled={running}
          >
            {cities.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
            <option value={CUSTOM}>Other city… (type below)</option>
          </select>
        </div>
        {city === CUSTOM && (
          <input
            className="input"
            placeholder="Type any city name"
            value={customCity}
            onChange={(e) => setCustomCity(e.target.value)}
            disabled={running}
          />
        )}
      </div>

      <div className="field">
        <label>Business niche</label>
        <div className="select-wrap">
          <select
            className="select"
            value={niche}
            onChange={(e) => setNiche(e.target.value)}
            disabled={running}
          >
            <option value="" disabled>
              Select a category…
            </option>
            {(meta?.niche_categories || []).map((group) => (
              <optgroup key={group.group} label={group.group}>
                {group.niches.map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </optgroup>
            ))}
            <option value={CUSTOM}>Custom niche… (type below)</option>
          </select>
        </div>
        {niche === CUSTOM && (
          <input
            className="input"
            placeholder='e.g. "axe throwing venue"'
            value={customNiche}
            onChange={(e) => setCustomNiche(e.target.value)}
            disabled={running}
          />
        )}
      </div>

      <div className="field">
        <label>Max results — {maxResults}</label>
        <div className="range-row">
          <input
            type="range"
            min="5"
            max="60"
            step="5"
            value={maxResults}
            onChange={(e) => setMaxResults(Number(e.target.value))}
            disabled={running}
          />
        </div>
      </div>

      <button className="btn btn-primary btn-block" onClick={start} disabled={running}>
        {running ? (
          <>
            <span className="spinner" /> Working…
          </>
        ) : (
          "Find Leads →"
        )}
      </button>

      {job && (
        <div className="progress-wrap">
          <div className="progress-track">
            <div
              className="progress-fill"
              style={{ width: `${Math.round((job.progress || 0) * 100)}%` }}
            />
          </div>
          <div className="progress-msg">
            {job.error ? `❌ ${job.error}` : job.message}
          </div>
        </div>
      )}
    </div>
  );
}
