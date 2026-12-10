# Background Knowledge

General concepts that cut across every file in this project — not tied to
one language. Read this alongside [javascript.md](./javascript.md),
[react.md](./react.md), [python.md](./python.md),
[yaml-github-actions.md](./yaml-github-actions.md), and
[pytest.md](./pytest.md).

---

## 1. Client vs server, and the request-response cycle

Every web app has (at least) two separate programs talking to each other:

- **Client** — runs in the user's browser. In this project, that's the
  React app ([Pantry.js](../HelloFX-Web/frontend/src/pages/Pantry.js) etc).
  It draws the UI and reacts to clicks.
- **Server** — runs somewhere else (your machine, or a cloud host later).
  In this project, that's the FastAPI app ([app.py](../HelloFX-Web/backend/app.py)).
  It stores data and answers questions.

They never share memory directly — the only way they communicate is by
sending messages over a network, following the **request-response cycle**:
1. Client sends a **request** ("give me the pantry items")
2. Server processes it, talks to the database if needed
3. Server sends back a **response** (the data, or an error)

This is why `fetch()` in React and `@app.get(...)` in FastAPI have to agree
on a URL and a data format — they're two independent programs, only
connected by HTTP.

→ https://www.geeksforgeeks.org/client-server-model/

---

## 2. REST APIs and HTTP methods

**REST** is just a convention for organizing URLs and HTTP methods so
they're predictable. This project's backend follows it:

| Method | Meaning | Example in this project |
|---|---|---|
| `GET` | Read data | `GET /api/pantry` — list all items |
| `POST` | Create new data | `POST /api/pantry` — add an item |
| `PUT` | Update existing data | `PUT /api/pantry/{id}` — edit an item |
| `DELETE` | Remove data | `DELETE /api/pantry/{id}` — delete an item |

**Status codes** tell you the outcome of a request:
- `200` — success (general)
- `201` — success, and something was created (used on the `POST` routes)
- `400` — the client sent something wrong (e.g. blank name)
- `404` — nothing found at that URL
- `500` — the server itself broke

**In the project**, the frontend checks this directly:
```js
if (!res.ok) throw new Error("Failed to fetch pantry");
```
`res.ok` is `true` only for 200-range status codes — this line is how the
frontend notices the backend returned an error.

→ https://www.w3schools.com/tags/ref_httpmethods.asp
→ https://www.w3schools.com/tags/ref_httpmessages.asp

---

## 3. JSON — the shared language between frontend and backend

JavaScript and Python are different languages with different data
structures. **JSON** (JavaScript Object Notation) is the shared, plain-text
format both sides agree to use when sending data over the network.

```json
{ "name": "eggs", "quantity": 6, "expires_at": null }
```
This looks almost identical to a JS object and a Python dict, which is
exactly why it's a convenient universal format. On the JS side:
`JSON.stringify()` / `res.json()`. On the Python side, FastAPI does the
conversion for you automatically — a Pydantic model like `PantryItemCreate`
is essentially a JSON shape definition (see python.md section 7).

---

## 4. Databases and basic SQL

This project stores data in **SQLite**, a lightweight database that lives
in a single file (`grocery.db`) rather than needing a separate server.

Core vocabulary:
- **Table** — like a spreadsheet (e.g. `pantry_items`)
- **Row** — one record (one pantry item)
- **Column** — one field (name, quantity, etc.)

Basic SQL commands used in `app.py`:
```sql
SELECT * FROM pantry_items ORDER BY category, name;   -- read all rows
INSERT INTO pantry_items (name, quantity) VALUES (?, ?);  -- add a row
UPDATE pantry_items SET quantity = ? WHERE id = ?;      -- change a row
DELETE FROM pantry_items WHERE id = ?;                  -- remove a row
```
The `?` placeholders are filled in safely by the Python code (see
`conn.execute(sql, (values,))` in app.py) — this prevents a security issue
called SQL injection, where user input could otherwise be crafted to run
unintended SQL commands.

→ https://www.w3schools.com/sql/sql_intro.asp

---

## 5. Environment variables and secrets

Some values (API keys, secret tokens) shouldn't be hardcoded into your
source code — especially code pushed to a public GitHub repo. **Environment
variables** are values set outside the code, in the operating system or a
`.env` file, and read at runtime.

```python
import os
api_key = os.getenv("SPOONACULAR_KEY")
```
If `SPOONACULAR_KEY` isn't set, `os.getenv` returns `None` instead of
crashing — you'd usually check for that and raise a clear error.

This project doesn't need external API keys yet (backend is fully local
SQLite), but this becomes essential from Week 3 onward per the build plan
(Spoonacular, Anthropic keys).

→ https://www.geeksforgeeks.org/python-os-getenv-method/

---

## 6. CORS — why browsers block cross-origin requests by default

Browsers enforce a security rule called the **same-origin policy**: a
webpage loaded from one origin (e.g. `http://localhost:3000`) can't make
requests to a different origin (e.g. `http://localhost:5000`) unless that
server explicitly allows it. Without this rule, any malicious website could
silently make requests to your bank's API using your logged-in session.

**CORS** (Cross-Origin Resource Sharing) is the mechanism servers use to
explicitly opt in to allowing requests from other origins.

**In the project:**
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
```
This tells the FastAPI backend "allow requests from any origin" — necessary
because the React dev server (`localhost:3000`) and the FastAPI server
(`localhost:5000`) are technically different origins (different ports).
`allow_origins=["*"]` is fine for local development, but should be locked
down to your actual frontend's domain before deploying to production (see
the Week 8 deploy prep in the build plan).

→ https://www.geeksforgeeks.org/what-is-cors-cross-origin-resource-sharing/

---

## 7. Git and GitHub basics

**Git** tracks changes to your code over time, locally on your machine.
**GitHub** hosts a copy of that history online so others (or your future
self) can access it.

Core commands used in this project's workflow:
```
git add .                 # stage changes (mark them to be included in the next commit)
git commit -m "message"    # save a snapshot with a description
git push origin dev         # upload your commits to GitHub, to the dev branch
git branch --show-current   # check which branch you're currently on
```

**Branches** let you work on something without affecting the main code:
```
git checkout -b dev    # create and switch to a new branch called dev
```
This project uses `main` (stable) and `dev` (active work) — see the CI
setup notes for why.

**Pull requests (PRs)** are GitHub's mechanism for proposing "merge my `dev`
branch into `main`" — and where you'd see the CI pipeline (ci.yml) run
automatically before you approve the merge.

→ https://www.w3schools.com/git/
→ https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests

---

## 8. Async / concurrency, compared across JS and Python

Both languages let a program "wait" for something slow (a network request,
a database query) without freezing everything else — but the mechanism
differs slightly.

**JavaScript** is single-threaded with an event loop: `await` pauses just
the current function, letting other code run in the meantime, then resumes
when the awaited thing finishes (javascript.md section 10).

**Python's `async def`** works on the same core idea, but ordinary Python
functions are synchronous by default — you have to opt in to async
explicitly (python.md section 9), and it only helps if the entire call
chain is async-aware.

**In this project:** the backend's route functions (`get_pantry_items`,
etc.) are plain `def`, not `async def`, because SQLite queries here are
fast and don't benefit from async. The `lifespan` function is `async def`
only because FastAPI's startup/shutdown system requires that specific
shape, not because it's doing anything slow.

---

## Quick index of all docs

| File | Covers |
|---|---|
| [javascript.md](./javascript.md) | JS fundamentals: variables, functions, objects, async, fetch, JSON |
| [react.md](./react.md) | Components, JSX, props, `useState`, `useEffect`, controlled inputs |
| [python.md](./python.md) | Python fundamentals: types, functions, classes, decorators, `async def` |
| [yaml-github-actions.md](./yaml-github-actions.md) | YAML syntax, GitHub Actions workflows/jobs/steps |
| [pytest.md](./pytest.md) | Testing concepts: `assert`, `TestClient`, plus a Jest comparison |
| **background-knowledge.md** (this file) | Client/server, REST, JSON, SQL, env vars, CORS, Git, async concepts |

**Not yet covered** (future topics per your learning goals): Docker,
PyTorch, SQL migrations/ORMs, deployment platforms (Vercel/Render). Per the
docs maintenance convention, a new doc file gets created for each of these
when that code is actually written.
