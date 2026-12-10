import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";

export default function WasteTracker() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => { api("/waste/summary").then(setData).catch((e) => setError(e.message)); }, []);

  if (error) return <div className="page"><p style={{ color: "red" }}>{error}</p></div>;
  if (!data) return <div className="page"><p>Loading…</p></div>;

  const pct = Math.round(data.waste_rate * 100);
  return (
    <div className="page">
      <h1 className="page-title">Food Waste Tracker</h1>
      <div className="card detail">
        <p>When you delete a pantry item it's logged as <b>used</b>, or as <b>wasted</b> if it had already expired.</p>
        <div className="stats">
          <div><strong>{data.used}</strong><span>used</span></div>
          <div><strong>{data.wasted}</strong><span>wasted</span></div>
          <div><strong>{pct}%</strong><span>waste rate</span></div>
        </div>
        <h3>Most wasted</h3>
        {data.most_wasted.length === 0 ? <p className="muted">Nothing wasted yet 🎉</p> : (
          <ul>{data.most_wasted.map((m) => <li key={m.name}>{m.name} — {m.times}×</li>)}</ul>
        )}
      </div>
      <Link to="/" className="btn btn-grey">Back to Main Menu</Link>
    </div>
  );
}
