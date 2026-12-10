import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { expiryStatus } from "../lib/expiry";

// One blank form. Used for the initial state AND to reset after saving.
const EMPTY_FORM = { name: "", category: "produce", quantity: 1, unit: "", expires_at: "" };

const CATEGORIES = [
  ["produce", "Produce"], ["dairy", "Dairy"], ["meat and fish", "Meat and Fish"],
  ["dry goods", "Dry Goods"], ["frozen", "Frozen"], ["condiments", "Condiments"],
  ["snacks", "Snacks"], ["other", "Other"],
];
const UNITS = ["", "g", "kg", "ml", "l", "tbsp", "tsp", "cup"];

export default function Pantry() {
  // ── State (React hooks) ────────────────────────────────────────────────
  const [items, setItems] = useState([]);       // rows returned by the backend
  const [loading, setLoading] = useState(true); // true while a fetch is in flight
  const [error, setError] = useState(null);     // message to show if something failed
  const [form, setForm] = useState(EMPTY_FORM); // the add/edit form's inputs
  // null = we're adding a new item; a number = we're editing the item with that id
  const [editingId, setEditingId] = useState(null);

  async function fetchItems() {
    setLoading(true);
    setError(null);
    try {
      setItems(await api("/pantry"));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // [] = run once, when the page first appears
  useEffect(() => { fetchItems(); }, []);

  // Add OR update, depending on whether we're in edit mode.
  async function saveItem() {
    setError(null);
    // empty date string -> null so the backend stores "no expiry"
    const body = { ...form, expires_at: form.expires_at || null };
    try {
      if (editingId === null) {
        await api("/pantry", { method: "POST", body });
      } else {
        await api(`/pantry/${editingId}`, { method: "PUT", body });
      }
      setForm(EMPTY_FORM);
      setEditingId(null);
      fetchItems(); // refresh the table so the change shows immediately
    } catch (err) {
      setError(err.message); // e.g. "Name is required"
    }
  }

  // Copy the clicked row into the form and switch to edit mode.
  function startEdit(item) {
    setEditingId(item.id);
    setForm({
      name: item.name, category: item.category, quantity: item.quantity,
      unit: item.unit, expires_at: item.expires_at || "",
    });
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function cancelEdit() {
    setEditingId(null);
    setForm(EMPTY_FORM);
  }

  async function deleteItem(item) {
    if (!window.confirm(`Remove ${item.name} from your pantry?`)) return;
    try {
      await api(`/pantry/${item.id}`, { method: "DELETE" });
      fetchItems();
    } catch (err) {
      setError(err.message);
    }
  }

  // Items expiring within 3 days (or already expired) get a banner at the top.
  const expiring = items.filter((i) => {
    const s = expiryStatus(i.expires_at);
    return s && s.level !== "ok";
  });

  return (
    <div className="page">
      <h1 className="page-title">My Pantry</h1>

      {expiring.length > 0 && (
        <div className="banner banner-warn" role="alert">
          ⚠ Use soon: {expiring.map((i) => i.name).join(", ")}{" "}
          <Link to="/recipes?use=expiring">→ find recipes</Link>
        </div>
      )}

      {/* ── Add / edit form ── */}
      <div className="card form-row">
        <h2>{editingId === null ? "Add Item" : "Edit Item"}</h2>

        {/* "Controlled" inputs: React state is the single source of truth.
            value= shows the state, onChange= writes the user's typing back to it. */}
        <input
          placeholder="Name (required)"
          value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })}
        />
        <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
          {CATEGORIES.map(([v, label]) => <option key={v} value={v}>{label}</option>)}
        </select>
        {/* Number() turns the typed string "6" into the number 6 */}
        <input
          type="number" min="0" value={form.quantity}
          onChange={(e) => setForm({ ...form, quantity: Number(e.target.value) })}
        />
        <select value={form.unit} onChange={(e) => setForm({ ...form, unit: e.target.value })}>
          {UNITS.map((u) => <option key={u} value={u}>{u || "— (count)"}</option>)}
        </select>
        <input
          type="date" value={form.expires_at}
          onChange={(e) => setForm({ ...form, expires_at: e.target.value })}
        />
        <button className="btn btn-green btn-sm" onClick={saveItem}>
          {editingId === null ? "Add to Pantry" : "Save Changes"}
        </button>
        {editingId !== null && (
          <button className="btn btn-grey btn-sm" onClick={cancelEdit}>Cancel</button>
        )}
      </div>

      {loading && <p>Loading…</p>}
      {error && <p style={{ color: "red" }}>{error}</p>}

      {!loading && !error && items.length === 0 && (
        <p style={{ color: "#777" }}>No items in your pantry yet.</p>
      )}

      {!loading && items.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Name</th><th>Category</th><th>Quantity</th><th>Unit</th><th>Expires</th><th></th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => {
              const status = expiryStatus(item.expires_at);
              return (
                <tr key={item.id}>
                  <td>{item.name}</td>
                  <td>{item.category}</td>
                  <td>{item.quantity}</td>
                  <td>{item.unit}</td>
                  <td>
                    {status ? <span className={`badge badge-${status.level}`}>{status.label}</span> : "—"}
                  </td>
                  <td className="actions">
                    <button className="btn btn-blue btn-sm" onClick={() => startEdit(item)}>Edit</button>
                    <button className="btn btn-red btn-sm" onClick={() => deleteItem(item)}>Delete</button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}

      <div style={{ marginTop: 24 }}>
        <Link to="/" className="btn btn-grey">Back to Main Menu</Link>
      </div>
    </div>
  );
}
