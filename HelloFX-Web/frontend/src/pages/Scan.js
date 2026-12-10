import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { api, API } from "../lib/api";

// Photo -> pantry. The image goes to the PyTorch model on the backend; we show
// its top guesses with confidence and let the user tick which ones to add.
// (The user always confirms - the model is a helper, not an authority.)
export default function Scan() {
  const [info, setInfo] = useState(null);       // is the model available? how accurate?
  const [preview, setPreview] = useState(null); // local URL so the photo shows instantly
  const [preds, setPreds] = useState([]);
  const [picked, setPicked] = useState({});     // { label: true } for ticked guesses
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [message, setMessage] = useState(null);

  useEffect(() => { api("/vision/info").then(setInfo).catch(() => setInfo({ available: false })); }, []);

  async function onFile(e) {
    const file = e.target.files[0];
    if (!file) return;
    setPreview(URL.createObjectURL(file));
    setPreds([]); setPicked({}); setError(null); setMessage(null); setBusy(true);
    try {
      // Files can't go through api() (it sends JSON), so use FormData directly.
      // Don't set Content-Type: the browser adds the multipart boundary itself.
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API}/vision/classify`, { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Classification failed");
      setPreds(data.predictions);
      // pre-tick the single most likely guess
      if (data.predictions[0]) setPicked({ [data.predictions[0].label]: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function addPicked() {
    const labels = Object.keys(picked).filter((l) => picked[l]);
    try {
      for (const label of labels) {
        await api("/pantry", { method: "POST", body: { name: label.replace(/_/g, " "), category: "other", quantity: 1, unit: "" } });
      }
      setMessage(`Added ${labels.length} item(s) to your pantry.`);
      setPicked({});
    } catch (err) { setError(err.message); }
  }

  const acc = info?.metrics?.test_accuracy;
  return (
    <div className="page">
      <h1 className="page-title">Photograph Food</h1>
      <div className="card detail">
        {info && !info.available && (
          <p className="banner banner-warn">The image model isn't installed on this server (see README → "Train the model").</p>
        )}
        {acc !== undefined && (
          <p className="muted">
            Model: {info.metrics.model} · {info.metrics.num_classes} food types ·
            {" "}{(acc * 100).toFixed(1)}% top-1 / {(info.metrics.test_top5_accuracy * 100).toFixed(1)}% top-5 accuracy on {info.metrics.test_images} unseen test photos.
          </p>
        )}
        <div className="dropzone">
          <input type="file" accept="image/*" capture="environment" onChange={onFile} aria-label="Choose a food photo" />
        </div>
        {preview && <img src={preview} alt="your upload" style={{ maxWidth: "100%", maxHeight: 280, marginTop: 12, borderRadius: 8 }} />}
        {busy && <p>Analysing…</p>}
        {error && <p style={{ color: "red" }}>{error}</p>}
        {preds.length > 0 && (
          <>
            <h3>Looks like… (tick what to add)</h3>
            <ul className="shopping">
              {preds.map((p) => (
                <li key={p.label}>
                  <label>
                    <input type="checkbox" checked={!!picked[p.label]}
                           onChange={() => setPicked({ ...picked, [p.label]: !picked[p.label] })} />
                    <span>{p.label.replace(/_/g, " ")}</span>
                    <small>{Math.round(p.confidence * 100)}%</small>
                  </label>
                </li>
              ))}
            </ul>
            <button className="btn btn-green" onClick={addPicked}>Add ticked to pantry</button>
          </>
        )}
        {message && <p style={{ color: "#2e7d32" }}>{message} <Link to="/pantry">Open pantry →</Link></p>}
      </div>
      <Link to="/" className="btn btn-grey">Back to Main Menu</Link>
    </div>
  );
}
