# Testing Basics: pytest (and Jest, for comparison)

Covers the concepts behind [test_app.py](../HelloFX-Web/backend/test_app.py)
(pytest, backend) with a shorter cross-reference to
[Pantry.test.js](../HelloFX-Web/frontend/src/pages/Pantry.test.js) (Jest,
frontend) — because it's the exact same underlying idea in a different
language. Builds on [python.md](./python.md) (functions, `with`, decorators).

---

## 1. What a test actually is

A test is a small script that:
1. Runs a bit of your real code
2. Checks the result matches what you expect
3. Reports pass or fail

Nothing magic — you could do this by hand by running your app and clicking
around, but tests do it automatically, every time, in seconds, and catch
regressions before they reach production.

**"Smoke test"** — the simplest kind of test: does the thing even turn on
without crashing? It doesn't check every detail, just "is this obviously
broken". That's exactly what's in this project's test files so far.

---

## 2. `assert` — the core building block

`assert` is a plain Python keyword: "I claim this is true. If it's wrong,
crash right here and report it."

```python
assert 1 + 1 == 2        # passes silently
assert 1 + 1 == 3        # raises AssertionError — this is what "failing a test" means
```

pytest doesn't need any special assertion functions — it detects a plain
`assert` failing and reports it nicely, showing you the values involved.

**In the project:**
```python
assert response.status_code == 200
assert isinstance(response.json(), list)
```
Two claims: "the request succeeded" and "the response body is a list".

→ https://www.w3schools.com/python/ref_keyword_assert.asp

---

## 3. How pytest finds and runs your tests

pytest automatically discovers tests by naming convention — no manual
registration needed:
- Files named `test_*.py` or `*_test.py`
- Functions inside them named `test_*`

```python
def test_something():        # pytest will run this
    assert True

def check_something():       # pytest will IGNORE this — wrong prefix
    assert True
```

Run it from a terminal with:
```
pytest
```
It searches the current folder (and subfolders) for matching files, runs
every matching function, and prints a summary: how many passed, how many
failed, and why.

**In the project:** [test_app.py](../HelloFX-Web/backend/test_app.py)
contains `test_get_pantry_returns_list` and `test_health_check` — both
match the naming convention, so pytest picks them up automatically.

→ https://www.geeksforgeeks.org/pytest-tutorial/

---

## 4. Naming tests well

The function name is documentation — pytest prints it when reporting
results, especially on failure. Name it after *what should be true*, not
*what it does mechanically*.

```python
# vague
def test_1():
    ...

# clear — describes the expected behaviour
def test_get_pantry_returns_list():
    ...
```

---

## 5. `TestClient` — testing an API without a real server

FastAPI's `TestClient` is a fake browser: it lets you send HTTP requests to
your app in memory, without starting a real server on a real port.

```python
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)
response = client.get("/some-route")
```
`response` holds everything the route returned: `.status_code`, and
`.json()` to parse the body.

**Why `with` matters here — a real bug we hit and fixed:**
```python
with TestClient(app) as client:
    response = client.get("/api/pantry")
```
`with` isn't optional style here — it properly *starts* the app, which
triggers FastAPI's `lifespan` function (see python.md section 9), which is
what creates the database tables via `init_db()`. Without `with`, the app
object exists but was never "switched on" — the first version of this test
failed with `sqlite3.OperationalError: no such table: pantry_items` because
of exactly this.

→ https://fastapi.tiangolo.com/tutorial/testing/

---

## 6. Reading test output

A passing run looks like:
```
..                                                                       [100%]
2 passed in 2.57s
```
Each `.` represents one passing test. A failure looks like:
```
F.                                                                       [100%]
FAILED test_app.py::test_get_pantry_returns_list - sqlite3.OperationalError: no such table: pantry_items
1 failed, 1 passed in 0.84s
```
`F` = failed, `.` = passed, shown in the order tests ran. The `FAILED` line
underneath tells you exactly which test and what error caused it — always
read this line first when something breaks.

---

## 7. Cross-reference: Jest (the JS equivalent)

Your frontend tests use **Jest** instead of pytest — different tool,
same underlying concept: name a function `test(...)`, make claims with
`expect(...)`, and the runner reports pass/fail.

```js
test("adds numbers", () => {
  expect(1 + 1).toBe(2);
});
```
`expect(actual).toBe(expected)` is Jest's version of Python's `assert
actual == expected`.

**Mocking — a concept that only shows up on the JS side so far:**
```js
global.fetch = jest.fn(() =>
  Promise.resolve({ ok: true, json: () => Promise.resolve([]) })
);
```
This replaces the real `fetch` function with a fake one that returns
canned data, so the test doesn't need a real backend running. The Python
tests in this project don't need this trick because `TestClient` talks to
a *real* (temporary) SQLite database — there's nothing to fake.

**Async waiting — same idea, different syntax:**
```js
const heading = await screen.findByText("My Pantry");
```
`findByText` waits (polls) for something to appear, because the component
starts in a loading state before the mocked fetch resolves. Comparable to
Python's `await` (python.md section 9), just applied to checking the screen
instead of an API call.

**Side-by-side summary:**

| Concept | pytest (Python) | Jest (JS) |
|---|---|---|
| Define a test | `def test_x():` | `test("x", () => {})` |
| Make a claim | `assert a == b` | `expect(a).toBe(b)` |
| Run once, no watch mode | (default) | `--watchAll=false` |
| Fake a dependency | not used here | `jest.fn(...)` |

→ https://jestjs.io/docs/getting-started
→ https://testing-library.com/docs/queries/about/

---

## Next
[background-knowledge.md](./background-knowledge.md) ties everything
together — Git, REST APIs, databases, CORS, and other concepts that cut
across all the languages covered so far.
