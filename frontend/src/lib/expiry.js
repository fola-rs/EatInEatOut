// Pure helper: how many whole days until a "YYYY-MM-DD" date?
// Negative = already expired, 0 = today. Kept separate from React so it is
// trivially unit-testable (see expiry.test.js).

export function daysUntil(dateStr, today = new Date()) {
  if (!dateStr) return null;
  const [y, m, d] = dateStr.split("-").map(Number);
  const target = Date.UTC(y, m - 1, d);
  const now = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate());
  return Math.round((target - now) / 86400000); // ms per day
}

// Maps the day count to a label + CSS class used for the coloured badge.
export function expiryStatus(dateStr, today = new Date()) {
  const days = daysUntil(dateStr, today);
  if (days === null) return null;
  if (days < 0) return { label: "Expired", level: "expired" };
  if (days === 0) return { label: "Expires today", level: "soon" };
  if (days <= 3) return { label: `Expires in ${days}d`, level: "soon" };
  return { label: dateStr, level: "ok" };
}
