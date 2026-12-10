import { daysUntil, expiryStatus } from "./expiry";

const today = new Date(2026, 5, 10); // 10 June 2026 (months are 0-based)

test("daysUntil counts whole days", () => {
  expect(daysUntil("2026-06-10", today)).toBe(0);
  expect(daysUntil("2026-06-13", today)).toBe(3);
  expect(daysUntil("2026-06-08", today)).toBe(-2);
  expect(daysUntil(null, today)).toBeNull();
});

test("expiryStatus flags items within 3 days and expired ones", () => {
  expect(expiryStatus("2026-06-09", today).level).toBe("expired");
  expect(expiryStatus("2026-06-12", today).level).toBe("soon");
  expect(expiryStatus("2026-07-01", today).level).toBe("ok");
  expect(expiryStatus("", today)).toBeNull();
});
