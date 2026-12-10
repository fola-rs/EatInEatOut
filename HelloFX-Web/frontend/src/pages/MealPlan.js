import React, { useState, useEffect, useCallback } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";

const MEALS = ["breakfast", "lunch", "dinner"];
const today = () => new Date().toISOString().slice(0, 10);

// Shift a YYYY-MM-DD string by N days (used by the prev/next week buttons).
function addDays(dateStr, n) {
  const d = new Date(dateStr + "T00:00:00Z");
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

export default function MealPlan() {
  const [start, setStart] = useState(today());
  const [plan, setPlan] = useState(null);
  const [error, setError] = useState(null);
  const [message, setMessage] = useState(null);

  // useCallback keeps the same function between renders unless `start` changes,
  // so it's safe to list as a useEffect dependency.
  const load = useCallback(async () => {
    try {
      setPlan(await api(`/meal-plan?start=${start}`));
      setError(null);
    } catch (e) { setError(e.message); }
  }, [start]);

  useEffect(() => { load(); }, [load]);

  async function autoFill() {
    const res = await api(`/meal-plan/auto-fill?start=${start}`, { method: "POST" });
    setMessage(`Planned ${res.filled.length} dinner(s) from your pantry.`);
    load();
  }

  async function clearMeal(id) {
    await api(`/meal-plan/${id}`, { method: "DELETE" });
    load();
  }

  async function makeGroceryList() {
    const res = await api(`/grocery/generate?start=${start}`, { method: "POST" });
    setMessage(`Grocery list updated: ${res.added} item(s) to buy for ${res.meals_planned} planned meal(s).`);
  }

  return (
    <div className="page">
      <h1 className="page-title">Meal Plan</h1>
      <div className="card form-row">
        <button className="btn btn-grey btn-sm" onClick={() => setStart(addDays(start, -7))}>← Prev week</button>
        <strong>Week of {start}</strong>
        <button className="btn btn-grey btn-sm" onClick={() => setStart(addDays(start, 7))}>Next week →</button>
        <button className="btn btn-blue btn-sm" onClick={autoFill}>Auto-fill dinners</button>
        <button className="btn btn-green btn-sm" onClick={makeGroceryList}>Make grocery list</button>
      </div>
      {message && <div className="banner banner-ok">{message} <Link to="/grocery">Open list →</Link></div>}
      {error && <p style={{ color: "red" }}>{error}</p>}

      {plan && (
        <table className="plan">
          <thead><tr><th>Day</th>{MEALS.map((m) => <th key={m}>{m}</th>)}</tr></thead>
          <tbody>
            {plan.days.map((day) => (
              <tr key={day.date}>
                <td>{new Date(day.date + "T00:00:00Z").toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" })}</td>
                {MEALS.map((m) => {
                  const e = day.meals[m];
                  return (
                    <td key={m}>
                      {e ? (
                        <>
                          <Link to={`/recipes/${e.recipe_id}`}>{e.recipe_name}</Link> <small>×{e.servings}</small>
                          <button className="btn-x" aria-label={`remove ${e.recipe_name}`} onClick={() => clearMeal(e.id)}>✕</button>
                        </>
                      ) : <span className="muted">—</span>}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <p className="muted" style={{ marginTop: 12 }}>Add specific meals from any recipe page.</p>
      <div style={{ marginTop: 24 }}><Link to="/" className="btn btn-grey">Back to Main Menu</Link></div>
    </div>
  );
}
