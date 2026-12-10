import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { api, API } from "../lib/api";

// Photo -> pantry. The backend finds every food in the photo and we draw a box
// round each one. The user always confirms: the model is a helper, not an authority.

// Below this the model isn't sure, so we leave the food unticked.
const SURE = 0.5;

export default function ScanFood() {
  const [available, setAvailable] = useState(true); // is the model installed on the server?
  const [preview, setPreview] = useState(null);     // local URL so the photo shows instantly
  const [items, setItems] = useState(null);         // null = no photo yet, [] = found nothing
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [message, setMessage] = useState(null);

  useEffect(() => {
    api("/vision/info").then((i) => setAvailable(i.available)).catch(() => setAvailable(false));
  }, []);

  async function onFile(e) {
    const file = e.target.files[0];
    if (!file) return;
    setPreview(URL.createObjectURL(file));
    setItems(null); setError(null); setMessage(null); setBusy(true);
    try {
      // Files can't go through api() (it sends JSON), so use FormData directly.
      // Don't set Content-Type: the browser adds the multipart boundary itself.
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API}/vision/scan`, { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Couldn't read that photo");
      setItems(data.items.map((i) => ({ ...i, name: i.label, quantity: i.count, picked: i.confidence >= SURE })));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  // Change one field of one food: name, quantity or picked.
  function change(index, field, value) {
    setItems(items.map((item, i) => (i === index ? { ...item, [field]: value } : item)));
  }

  const picked = (items || []).filter((i) => i.picked && i.name.trim() && Number(i.quantity) > 0);

  async function addPicked() {
    setError(null);
    let added = [];
    try {
      for (const item of picked) {
        await api("/pantry", {
          method: "POST",
          body: { name: item.name.trim(), category: "other", quantity: Number(item.quantity), unit: "" },
        });
        added.push(item);
      }
      setMessage(`Added ${added.length} ${added.length === 1 ? "food" : "foods"} to your pantry.`);
    } catch (err) {
      setError(err.message);
    }
    // Untick what was saved, so clicking again can't add it twice.
    setItems(items.map((i) => (added.includes(i) ? { ...i, picked: false } : i)));
  }

  return (
    <div className="page">
      <h1 className="page-title">Photograph Food</h1>
      <div className="card detail">
        {!available && (
          <p className="banner banner-warn">The image model isn't installed on this server (see README → "Photo recognition").</p>
        )}
        <div className="dropzone">
          <p style={{ marginBottom: 10 }}>Take a photo of your shopping, worktop or a fridge shelf</p>
          <input type="file" accept="image/*" capture="environment" onChange={onFile} aria-label="Choose a food photo" />
        </div>

        {preview && (
          <div className="scan-photo">
            <img src={preview} alt="your upload" />
            {(items || []).flatMap((item, i) => item.boxes.map((b, j) => (
              // Boxes arrive as fractions of the photo, so % keeps them lined up at any size.
              <div key={`${i}-${j}`} className={`scan-box ${item.picked ? "" : "scan-box-off"}`}
                   style={{ left: `${b[0] * 100}%`, top: `${b[1] * 100}%`, width: `${b[2] * 100}%`, height: `${b[3] * 100}%` }}>
                <span>{item.name}</span>
              </div>
            )))}
          </div>
        )}

        {busy && <p>Looking for food…</p>}
        {error && <p style={{ color: "red" }}>{error}</p>}
        {items && items.length === 0 && <p>Couldn't find any food in that photo. Try getting closer.</p>}

        {items && items.length > 0 && (
          <>
            <h3>Found {items.length} {items.length === 1 ? "food" : "foods"}</h3>
            <p className="muted" style={{ marginBottom: 8 }}>Untick anything that's wrong, or click a name to change it.</p>
            <ul className="scan-list">
              {items.map((item, i) => (
                <li key={i}>
                  <input type="checkbox" checked={item.picked} aria-label={`add ${item.name}`}
                         onChange={() => change(i, "picked", !item.picked)} />
                  <input className="scan-name" value={item.name} list={`other-names-${i}`} aria-label={`name of food ${i + 1}`}
                         onChange={(e) => change(i, "name", e.target.value)} />
                  <datalist id={`other-names-${i}`}>
                    {item.alternatives.map((a) => <option key={a} value={a} />)}
                  </datalist>
                  <input className="scan-count" type="number" min="1" value={item.quantity} aria-label={`how many of food ${i + 1}`}
                         onChange={(e) => change(i, "quantity", e.target.value)} />
                  {item.confidence < SURE && <span className="badge badge-soon">not sure</span>}
                </li>
              ))}
            </ul>
            <button className="btn btn-green" onClick={addPicked} disabled={picked.length === 0}>
              Add {picked.length} to pantry
            </button>
          </>
        )}
        {message && <p style={{ color: "#2e7d32", marginTop: 10 }}>{message} <Link to="/pantry">Open pantry →</Link></p>}
      </div>
      <Link to="/" className="btn btn-grey">Back to Main Menu</Link>
    </div>
  );
}
