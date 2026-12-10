// Tiny wrapper around fetch() used by every page.
// Why: each page used to repeat "fetch, check res.ok, parse JSON, handle errors".
// Centralising it means one place to change the base URL and one consistent
// error message when the backend rejects a request.

export const API = process.env.REACT_APP_API_URL || "http://localhost:5000/api";

export async function api(path, options = {}) {
  const res = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
    // objects are turned into JSON text; undefined means "no body" (GET/DELETE)
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });
  if (!res.ok) {
    // FastAPI sends errors as {"detail": "..."} (a string for 400/404, a list for 422)
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (typeof data.detail === "string") detail = data.detail;
      else if (Array.isArray(data.detail)) detail = data.detail.map((d) => d.msg).join("; ");
    } catch (_) { /* response had no JSON body; keep the generic message */ }
    throw new Error(detail);
  }
  return res.json();
}
