"use client";

import { useEffect, useMemo, useState } from "react";

// ── Types ─────────────────────────────────────────────────────────────────────

interface Feed {
  id: string;
  name: string;
  source: string;
  frequency: string;
  record_label: string;
  expected_records: number;
  received_records: number;
  quality_score: number;
  status: "healthy" | "watch" | "degraded";
  issue_count: number;
}

interface Issue {
  id: string;
  feed_id: string;
  feed_name: string;
  dimension: string;
  check: string;
  severity: "critical" | "high" | "medium" | "low";
  record_key: string;
  detail: string;
}

interface Dashboard {
  as_of: string;
  summary: {
    feed_count: number;
    avg_quality_score: number;
    total_issues: number;
    feeds_degraded: number;
    by_dimension: Record<string, number>;
    by_severity: Record<string, number>;
  };
  feeds: Feed[];
  issues: Issue[];
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function scoreColor(score: number): string {
  if (score >= 90) return "#22c55e";
  if (score >= 75) return "#fbbf24";
  return "#f87171";
}

// ── Page ──────────────────────────────────────────────────────────────────────

export default function HomePage() {
  const [data, setData] = useState<Dashboard | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [feedFilter, setFeedFilter] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/dashboard")
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load"));
  }, []);

  const issues = useMemo(() => {
    if (!data) return [];
    return feedFilter
      ? data.issues.filter((i) => i.feed_id === feedFilter)
      : data.issues;
  }, [data, feedFilter]);

  return (
    <>
      <div className="page-header">
        <span className="eyebrow">Investment Operations</span>
        <h1 className="page-title">Data Quality Monitor</h1>
        <p className="page-sub">
          Continuous profiling of inbound data feeds — completeness, timeliness,
          validity, accuracy and consistency checks with a per-feed scorecard.
        </p>
      </div>

      {error && <div className="error-strip">Could not reach DQ API — {error}</div>}

      {!data && !error && (
        <div className="loading-row">
          <span className="spinner" /> Profiling feeds…
        </div>
      )}

      {data && (
        <>
          <div className="metrics">
            <div className="metric">
              <div className="metric-label">Feeds Monitored</div>
              <div className="metric-value">{data.summary.feed_count}</div>
              <div className="metric-sub">across investment systems</div>
            </div>
            <div className="metric">
              <div className="metric-label">Avg Quality Score</div>
              <div
                className="metric-value"
                style={{ color: scoreColor(data.summary.avg_quality_score) }}
              >
                {data.summary.avg_quality_score}
              </div>
              <div className="metric-sub">0–100 weighted</div>
            </div>
            <div className="metric">
              <div className="metric-label">Open Exceptions</div>
              <div className="metric-value accent">{data.summary.total_issues}</div>
              <div className="metric-sub">
                {data.summary.by_severity.critical ?? 0} critical
              </div>
            </div>
            <div className="metric">
              <div className="metric-label">Degraded Feeds</div>
              <div
                className={`metric-value ${
                  data.summary.feeds_degraded > 0 ? "red" : "green"
                }`}
              >
                {data.summary.feeds_degraded}
              </div>
              <div className="metric-sub">below 75 score</div>
            </div>
          </div>

          <div className="panel">
            <div className="panel-title">Feed Health</div>
            <div className="feed-grid">
              {data.feeds.map((f) => (
                <div
                  key={f.id}
                  className={`feed-card ${f.status}`}
                  onClick={() =>
                    setFeedFilter(feedFilter === f.id ? null : f.id)
                  }
                  style={{ cursor: "pointer" }}
                >
                  <div className="feed-head">
                    <div>
                      <div className="feed-id">{f.id}</div>
                      <div className="feed-name">{f.name}</div>
                      <div className="feed-source">{f.source}</div>
                    </div>
                    <div
                      className="score-ring"
                      style={{ color: scoreColor(f.quality_score) }}
                    >
                      {f.quality_score}
                    </div>
                  </div>
                  <div className="score-bar-track">
                    <div
                      className="score-bar-fill"
                      style={{
                        width: `${f.quality_score}%`,
                        background: scoreColor(f.quality_score),
                      }}
                    />
                  </div>
                  <div className="feed-foot">
                    <span className={`status-tag status-${f.status}`}>
                      {f.status}
                    </span>
                    <span>
                      {f.received_records}/{f.expected_records} · {f.issue_count}{" "}
                      issue{f.issue_count === 1 ? "" : "s"}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="panel">
            <div className="panel-title">Exceptions by Dimension</div>
            {Object.entries(data.summary.by_dimension)
              .sort((a, b) => b[1] - a[1])
              .map(([dim, count]) => {
                const max = Math.max(
                  1,
                  ...Object.values(data.summary.by_dimension)
                );
                return (
                  <div className="dim-row" key={dim}>
                    <span className="dim-name">{dim}</span>
                    <div className="dim-track">
                      <div
                        className="dim-fill"
                        style={{ width: `${(count / max) * 100}%` }}
                      />
                    </div>
                    <span className="dim-count">{count}</span>
                  </div>
                );
              })}
          </div>

          <div className="panel">
            <div className="panel-title">
              Exception Queue
              {feedFilter && ` — ${feedFilter}`} ({issues.length})
              {feedFilter && (
                <span
                  className="muted"
                  style={{ cursor: "pointer", marginLeft: 10, fontSize: 11 }}
                  onClick={() => setFeedFilter(null)}
                >
                  [clear filter]
                </span>
              )}
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Feed</th>
                    <th>Dimension</th>
                    <th>Check</th>
                    <th>Record</th>
                    <th>Severity</th>
                    <th>Detail</th>
                  </tr>
                </thead>
                <tbody>
                  {issues.map((i) => (
                    <tr key={i.id}>
                      <td className="mono-id">{i.id}</td>
                      <td>{i.feed_name}</td>
                      <td>
                        <span className="badge badge-dim">{i.dimension}</span>
                      </td>
                      <td>{i.check}</td>
                      <td className="muted">{i.record_key}</td>
                      <td>
                        <span className={`badge badge-${i.severity}`}>
                          {i.severity}
                        </span>
                      </td>
                      <td className="detail-cell">{i.detail}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="footer">
            <span>Data Quality Monitor · run as of {data.as_of}</span>
            <span>FastAPI · Next.js · djkimlab.com</span>
          </div>
        </>
      )}
    </>
  );
}
