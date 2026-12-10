import React, { useState, useEffect, useCallback } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";

// The shopping list. Big tick boxes so it's usable one-handed in a shop.
export default function GroceryList() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState(null);
  const [message, setMessage] = useState(null);
  const [name, setName] = useState("");

  const load = useCallback(async () => {
    try { setItems(await api("/grocery")); } catch (e) { setError(e.message); }
  }, []);
  useEffect(() => { load(); }, [load]);

  async function toggle(item) {
    // Optimistic update: flip the tick immediately, then tell the server.
    setItems((cur) => cur.map((i) => (i.id === item.id ? { ...i, checked: !i.checked } : i)));
    try {
      await api(`/grocery/${item.id}`, { method: "PATCH", body: { checked: !item.checked } });
    } catch (e) { setError(e.message); load(); } // roll back by reloading truth
  }

  async function addManual() {
    if (!name.trim()) return;
    try {
      await api("/grocery", { method: "POST", body: { name, quantity: 1, unit: "" } });
      setName("");
      load();
    } catch (e) { setError(e.message); }
  }

  async function remove(id) { await api(`/grocery/${id}`, { method: "DELETE" }); load(); }

  async function checkout() {
    const res = await api("/grocery/checkout", { method: "POST" });
    setMessage(`${res.moved_to_pantry} item(s) added to your pantry. Set expiry dates there.`);
    load();
  }

  const ticked = items.filter((i) => i.checked).length;

  return (
    <div className="page">
      <h1 className="page-title">Grocery List</h1>
      {message && <div className="banner banner-ok">{message} <Link to="/pantry">Open pantry →</Link></div>}
      {error && <p style={{ color: "red" }}>{error}</p>}

      <div className="card form-row">
        <input placeholder="Add an item" value={name} onChange={(e) => setName(e.target.value)}
               onKeyDown={(e) => e.key === "Enter" && addManual()} />
        <button className="btn btn-green btn-sm" onClick={addManual}>Add</button>
      </div>

      {items.length === 0 ? (
        <p className="muted">Nothing to buy. Plan some meals, then press "Make grocery list".</p>
      ) : (
        <ul className="shopping">
          {items.map((i) => (
            <li key={i.id} className={i.checked ? "done" : ""}>
              <label>
                <input type="checkbox" checked={i.checked} onChange={() => toggle(i)} />
                <span>{i.name}</span>
                <small>{i.quantity}{i.unit && ` ${i.unit}`}</small>
              </label>
              <button className="btn-x" aria-label={`delete ${i.name}`} onClick={() => remove(i.id)}>✕</button>
            </li>
          ))}
        </ul>
      )}

      <p>{ticked} of {items.length} ticked</p>
      <button className="btn btn-blue" disabled={ticked === 0} onClick={checkout}>
        Done shopping → move ticked to pantry
      </button>
      <div style={{ marginTop: 24 }}><Link to="/" className="btn btn-grey">Back to Main Menu</Link></div>
    </div>
  );
}
