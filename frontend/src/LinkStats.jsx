import { useEffect, useRef, useState } from "react";
import { getAnalytics } from "./api";
import { useLiveClicks } from "./useLiveClicks";

function BarChart({ data, total }) {
  const W = 600, H = 140, gap = 2;
  const max = Math.max(1, ...data.map((d) => d.clicks));
  const bw = W / data.length - gap;
  return (
    <svg viewBox={`0 0 ${W} ${H + 24}`} className="chart" role="img"
      aria-label={`Bar chart of clicks per day. ${total} clicks in this period.`}>
      <text x="0" y="10" className="axis">{max}</text>
      {data.map((d, i) => {
        const h = (d.clicks / max) * (H - 16);
        return (
          <rect key={d.date} x={i * (bw + gap)} y={H - h} width={bw} height={d.clicks ? Math.max(h, 2) : 0} rx="1">
            <title>{`${d.date}: ${d.clicks} ${d.clicks === 1 ? "click" : "clicks"}`}</title>
          </rect>
        );
      })}
      <line x1="0" x2={W} y1={H} y2={H} className="baseline" />
      <text x="0" y={H + 17} className="axis">{data[0].date}</text>
      <text x={W} y={H + 17} className="axis" textAnchor="end">{data[data.length - 1].date}</text>
    </svg>
  );
}

function Breakdown({ title, rows }) {
  const max = Math.max(1, ...rows.map((r) => r.clicks));
  return (
    <section>
      <h3>{title}</h3>
      {rows.length === 0 ? (
        <p className="empty-small">No data yet</p>
      ) : (
        <ul className="breakdown">
          {rows.map((r) => (
            <li key={r.label}>
              <span className="label">{r.label}</span>
              <span className="track"><span className="fill" style={{ width: `${(r.clicks / max) * 100}%` }} /></span>
              <span className="num">{r.clicks}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

const LIVE_LABEL = { live: "Live", connecting: "Connecting...", offline: "Live updates off" };

export default function LinkStats({ code, onClicks }) {
  const [days, setDays] = useState(30);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [refreshTick, setRefreshTick] = useState(0); // bump to reload the numbers
  const [newClicks, setNewClicks] = useState(0);
  const debounce = useRef();

  // A click arrives over the WebSocket: show it right away, reload the charts shortly after
  const liveStatus = useLiveClicks(code, () => {
    setNewClicks((n) => n + 1);
    clearTimeout(debounce.current);
    debounce.current = setTimeout(() => {
      setRefreshTick((tick) => tick + 1);
      onClicks?.();
    }, 800);
  });
  useEffect(() => () => clearTimeout(debounce.current), []);

  useEffect(() => {
    let cancelled = false; // ignore late responses if the user switches range quickly
    setError("");
    getAnalytics(code, days)
      .then((d) => !cancelled && setData(d))
      .catch((e) => !cancelled && setError(e.message));
    return () => { cancelled = true; };
  }, [code, days, refreshTick]);

  if (error) {
    return (
      <div className="stats-error">
        <p className="notice notice-error" role="alert">{error}</p>
        <button type="button" className="text-button" onClick={() => setRefreshTick((tick) => tick + 1)}>
          Try again
        </button>
      </div>
    );
  }
  if (!data) return <p className="empty-small" role="status">Loading analytics…</p>;

  return (
    <div className="stats">
      <div className="stats-head">
        <p>
          <strong>{data.period_clicks}</strong> clicks in the last {data.period_days} days
          <span className="muted"> · {data.total_clicks} all time</span>
        </p>
        <span className={`live live-${liveStatus}`}>
          <span className="dot" aria-hidden="true" /> {LIVE_LABEL[liveStatus]}
          {newClicks > 0 && <span className="live-clicks">+{newClicks} just now</span>}
        </span>
        <div className="range" role="group" aria-label="Time range">
          {[7, 30, 90].map((n) => (
            <button key={n} type="button" aria-pressed={days === n} className={days === n ? "on" : ""}
              onClick={() => setDays(n)}>{n}d</button>
          ))}
        </div>
      </div>
      <BarChart data={data.per_day} total={data.period_clicks} />
      <div className="grid">
        <Breakdown title="Top referrers" rows={data.referrers} />
        <Breakdown title="Devices" rows={data.devices} />
        <Breakdown title="Browsers" rows={data.browsers} />
      </div>
    </div>
  );
}
