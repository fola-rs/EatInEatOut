# Change log & code walkthrough

Every push to `dev` gets an entry here. Each entry has:
- **Human note** – plain-English: what changed, why, what to try in the app.
- **Code tour** – which files, and how the important parts work.
- **AI-assisted?** – honest label for which parts were written with AI help,
  so you can explain them confidently in an interview.

Newest first.

---

## Push 1 — Sprint 1a: edit, delete and expiry flags

**Human note.** The pantry page can now do the full add / edit / delete cycle
from the browser (before, edit and delete only existed in the API). Anything
expiring in 3 days or less – or already expired – gets a coloured badge, and a
yellow "use soon" banner appears at the top of the page. The backend also now
refuses bad data (blank names, negative quantities, made-up dates) and returns
a proper 404 when you edit or delete something that no longer exists.

**Try it:** add "Yoghurt" expiring tomorrow → banner + amber badge. Click
Edit, change the quantity, Save. Click Delete.

**Code tour**
- `backend/app.py` – Pydantic `Field(min_length, ge=0)` and a `field_validator`
  on `expires_at` do the validation. `cursor.rowcount == 0` after UPDATE/DELETE
  means "no such id" → `HTTPException(404)`. `DB_PATH` can be overridden by the
  `EATINEATOUT_DB` env var.
- `backend/conftest.py` – pytest runs this first; it sets `EATINEATOUT_DB` to a
  temp file so tests never touch the real database.
- `backend/test_app.py` – CRUD round trip, 404s, 422 validation, expiring-soon.
- `frontend/src/lib/api.js` – one `api()` helper wrapping `fetch` (JSON in/out,
  readable error messages from FastAPI's `{"detail": ...}`).
- `frontend/src/lib/expiry.js` – pure date maths (`daysUntil`, `expiryStatus`);
  unit-tested in `expiry.test.js`.
- `frontend/src/pages/Pantry.js` – `editingId` state decides whether the form
  POSTs (add) or PUTs (edit). The expiring banner is just `items.filter(...)`.

**AI-assisted?** Yes – all of the above was written with Claude's help and
reviewed/run locally (6 pytest tests, 4 Jest tests passing).
