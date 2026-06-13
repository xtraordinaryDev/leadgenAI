import { useState } from "react";
import { api } from "../api";

function scoreClass(score) {
  if (score >= 80) return "score-hot";
  if (score >= 60) return "score-warm";
  return "score-cool";
}

const AUDIT_LABELS = {
  site_reachable: "Site reachable",
  https: "HTTPS",
  has_mobile_viewport_meta: "Mobile-friendly",
  detected_builder: "Builder",
  copyright_year: "Copyright year",
  title_tag: "Title tag",
  has_contact_form: "Contact form",
  page_size_kb: "Page size (KB)",
  load_time_seconds: "Load time (s)",
  error: "Error",
};

function formatAuditValue(value) {
  if (value === true) return "Yes";
  if (value === false) return "No";
  if (value === null || value === undefined || value === "") return "—";
  return String(value);
}

export default function LeadCard({ lead, statuses, emailEnabled, onStatusChange }) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const [showAudit, setShowAudit] = useState(false);
  const [emailBody, setEmailBody] = useState(lead.outreach_email || "");
  const [toEmail, setToEmail] = useState(lead.contact_email || "");
  const [subject, setSubject] = useState(
    `A quick idea for ${lead.name}'s online presence`
  );
  const [sending, setSending] = useState(false);
  const [sendResult, setSendResult] = useState(null); // {ok, message}
  const score = lead.score || 0;
  const noSite = !lead.website;

  const copyEmail = async () => {
    try {
      await navigator.clipboard.writeText(emailBody);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      /* clipboard unavailable */
    }
  };

  const sendEmail = async () => {
    setSendResult(null);
    setSending(true);
    try {
      await api.sendEmail(lead.id, {
        to_email: toEmail,
        subject,
        body: emailBody,
      });
      setSendResult({ ok: true, message: `Sent to ${toEmail}` });
      onStatusChange?.();
    } catch (err) {
      setSendResult({ ok: false, message: err.message });
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="card lead-card">
      <div className="lead-head" onClick={() => setOpen(!open)}>
        <div className={`lead-score ${scoreClass(score)}`}>
          {score}
          <small>SCORE</small>
        </div>
        <div className="lead-main">
          <div className="lead-name">
            {lead.name}
            {noSite && <span className="badge badge-nosite">🔥 NO WEBSITE</span>}
            <span className={`pill pill-${lead.status}`}>{lead.status}</span>
            {lead.emailed_at && <span className="pill pill-contacted">✉ emailed</span>}
          </div>
          <div className="lead-sub">
            <span>
              {lead.city}
              {lead.state ? `, ${lead.state}` : ""} · {lead.niche}
            </span>
            {lead.phone && <span>📞 {lead.phone}</span>}
            {lead.website && (
              <a
                href={lead.website}
                target="_blank"
                rel="noreferrer"
                onClick={(e) => e.stopPropagation()}
              >
                {lead.website.replace(/^https?:\/\//, "").replace(/\/$/, "")}
              </a>
            )}
          </div>
        </div>
        <div className="lead-meta">
          {lead.rating != null && (
            <span className="lead-rating">
              ★ {Number(lead.rating).toFixed(1)} ({lead.review_count || 0})
            </span>
          )}
          <span className={`caret ${open ? "open" : ""}`}>›</span>
        </div>
      </div>

      {open && (
        <div className="lead-body">
          <div>
            <h4>Why this lead scored {score}</h4>
            <ul className="reason-list">
              {(lead.reasons || []).map((reason, i) => (
                <li key={i}>{reason}</li>
              ))}
            </ul>
            {lead.pitch_angle && <div className="pitch-box">💡 {lead.pitch_angle}</div>}
            <div className="detail-rows">
              {lead.address && (
                <div>
                  <b>Address:</b> {lead.address}
                </div>
              )}
              {lead.maps_url && (
                <div>
                  <b>Google Maps:</b>{" "}
                  <a href={lead.maps_url} target="_blank" rel="noreferrer">
                    open listing ↗
                  </a>
                </div>
              )}
              {lead.emailed_at && (
                <div>
                  <b>Last emailed:</b>{" "}
                  {new Date(lead.emailed_at).toLocaleString()} →{" "}
                  {lead.contact_email}
                </div>
              )}
            </div>
            <div className="lead-actions">
              <button className="btn btn-ghost btn-sm" onClick={() => setShowAudit(!showAudit)}>
                {showAudit ? "Hide website audit" : "Show website audit"}
              </button>
            </div>
            {showAudit && (
              <div className="audit-grid">
                {lead.audit?.no_website ? (
                  <div className="audit-item">
                    <span>Website</span>
                    <b>None — hottest kind of lead 🔥</b>
                  </div>
                ) : (
                  Object.entries(AUDIT_LABELS)
                    .filter(([key]) => key in (lead.audit || {}))
                    .map(([key, label]) => (
                      <div className="audit-item" key={key}>
                        <span>{label}</span>
                        <b>{formatAuditValue(lead.audit[key])}</b>
                      </div>
                    ))
                )}
              </div>
            )}
          </div>

          <div>
            <h4>Outreach email</h4>
            {emailEnabled && (
              <div className="send-row">
                <input
                  className="input"
                  type="email"
                  placeholder="Recipient email (find it on their site or listing)"
                  value={toEmail}
                  onChange={(e) => setToEmail(e.target.value)}
                />
              </div>
            )}
            {emailEnabled && (
              <div className="send-row">
                <input
                  className="input"
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="Subject"
                />
              </div>
            )}
            <textarea
              className="email-area"
              value={emailBody}
              onChange={(e) => setEmailBody(e.target.value)}
            />
            {sendResult && (
              <div className={`send-result ${sendResult.ok ? "ok" : "err"}`}>
                {sendResult.ok ? "✓ " : "✕ "}
                {sendResult.message}
              </div>
            )}
            <div className="lead-actions">
              {emailEnabled && (
                <button
                  className="btn btn-primary btn-sm"
                  onClick={sendEmail}
                  disabled={sending || !toEmail}
                  title={!toEmail ? "Enter the recipient's email address first" : ""}
                >
                  {sending ? (
                    <>
                      <span className="spinner" /> Sending…
                    </>
                  ) : (
                    "Send email"
                  )}
                </button>
              )}
              <button
                className={`btn btn-sm ${emailEnabled ? "btn-ghost" : "btn-primary"}`}
                onClick={copyEmail}
              >
                {copied ? "✓ Copied!" : "Copy email"}
              </button>
              <div className="select-wrap" style={{ minWidth: 150 }}>
                <select
                  className="select"
                  value={lead.status}
                  onChange={async (e) => {
                    const data = await api.setStatus(lead.id, e.target.value);
                    onStatusChange?.(data.lead);
                  }}
                >
                  {statuses.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
