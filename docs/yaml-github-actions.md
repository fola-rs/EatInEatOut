# YAML and GitHub Actions Basics

Covers the syntax used in [ci.yml](../.github/workflows/ci.yml). YAML itself
is just a data format (like JSON, but for humans to write easily) — GitHub
Actions is the automation system that reads it and decides what to run.

---

## 1. What YAML is, and why it looks like that

YAML ("YAML Ain't Markup Language") is a way to write structured data using
indentation instead of brackets and braces. It's the same idea as JSON, just
friendlier to type by hand.

```yaml
name: Fola
age: 20
```
is equivalent to this JSON:
```json
{ "name": "Fola", "age": 20 }
```

**The rules that matter:**
- `key: value` — a colon and a space separates key from value
- Indentation (spaces, never tabs) shows nesting — like Python
- Lists use a dash:
  ```yaml
  fruits:
    - apple
    - banana
  ```
  is equivalent to `{ "fruits": ["apple", "banana"] }`
- Lists can also be written inline: `branches: [dev]` is the same as:
  ```yaml
  branches:
    - dev
  ```

**In the project:**
```yaml
on:
  push:
    branches: [dev]
```
Reads as: `on` → `push` → `branches` is a list containing `"dev"`.

→ https://www.geeksforgeeks.org/yaml-file-and-its-uses/
→ https://www.w3schools.io/file/yaml-introduction/ (YAML isn't on the main
  W3Schools site — this is a solid alternative reference)

---

## 2. Comments

```yaml
# This is a comment — everything after # on a line is ignored
name: CI  # this trailing comment is also ignored
```
Same idea as `//` in JS or `#` in Python, just always `#` in YAML.

**In the project:**
```yaml
# CI pipeline — runs on every push to dev, and on every pull request targeting main.
```
Comments here explain *why* a setting exists, not just restate the line —
useful since YAML has no room for lengthy explanation inline.

---

## 3. What GitHub Actions actually is

GitHub Actions is GitHub's built-in automation system. Any `.yml` file
placed inside `.github/workflows/` in your repo becomes a **workflow** — a
set of instructions GitHub runs automatically when something happens (a
push, a pull request, etc.).

The building blocks, from largest to smallest:
```
workflow (the whole .yml file)
  → jobs (independent units of work, can run in parallel)
    → steps (things done in order, within one job)
```

**In the project**, [ci.yml](../.github/workflows/ci.yml) is one workflow,
containing two jobs (`frontend` and `backend`), each with several steps.

→ https://docs.github.com/en/actions/writing-workflows/quickstart

---

## 4. `on:` — what triggers the workflow

```yaml
on:
  push:
    branches: [dev]
  pull_request:
    branches: [main]
```
Reads as: "run this workflow when someone pushes to the `dev` branch, OR
when a pull request is opened/updated targeting `main`."

Other common triggers you'll see in other projects:
```yaml
on:
  schedule:
    - cron: "0 0 * * *"   # runs on a timer, like a cron job
  workflow_dispatch:       # adds a manual "Run workflow" button on GitHub
```

**Why this project uses these two specifically:** pushing to `dev` should
immediately confirm nothing's broken. Opening a PR into `main` should be
double-checked before merging — you don't want to accidentally merge broken
code into your production branch.

→ https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs

---

## 5. `jobs:` and `runs-on:`

```yaml
jobs:
  frontend:
    runs-on: ubuntu-latest
  backend:
    runs-on: ubuntu-latest
```
Each key under `jobs:` (`frontend`, `backend`) is a job name you choose —
it's not a special keyword, just a label. `runs-on: ubuntu-latest` tells
GitHub what kind of machine to spin up — a fresh, temporary Linux computer,
used only for this run, then destroyed.

**Jobs run in parallel by default**, unless you explicitly tell one to wait
for another (using `needs:`, not used in this project yet). That's why
`frontend` and `backend` both start at the same time here — they're
independent, so there's no reason to make one wait for the other.

**In the project:**
```yaml
jobs:
  frontend:
    runs-on: ubuntu-latest
    ...
  backend:
    runs-on: ubuntu-latest
    ...
```

→ https://docs.github.com/en/actions/writing-workflows/choosing-what-your-workflow-does/jobs-in-a-workflow

---

## 6. `defaults:` — setting a working directory

```yaml
defaults:
  run:
    working-directory: HelloFX-Web/frontend
```
This project's code lives inside a subfolder (`HelloFX-Web/frontend`), not
the repo root. Without this, every command in the job would need to start
with `cd HelloFX-Web/frontend`. Setting it once here applies it to every
`run:` step in that job.

---

## 7. `steps:`, `uses:`, and `run:`

Each job has a list of **steps**, executed top to bottom. A step is either:

- `uses:` — run a pre-built action someone else wrote (reusable, versioned)
- `run:` — run a raw shell command yourself

```yaml
steps:
  - name: Checkout code
    uses: actions/checkout@v4

  - name: Install dependencies
    run: npm ci
```
`name:` is just a human-readable label shown in GitHub's UI — optional, but
good practice.

`actions/checkout@v4` is an official GitHub action that downloads your
repo's code into the VM — without this step, the VM would be empty and
there'd be nothing to test.

**In the project:**
```yaml
steps:
  - name: Checkout code
    uses: actions/checkout@v4

  - name: Set up Node.js
    uses: actions/setup-node@v4
    with:
      node-version: 20
      cache: npm
      cache-dependency-path: HelloFX-Web/frontend/package-lock.json

  - name: Install dependencies
    run: npm ci

  - name: Run tests
    run: npm test -- --watchAll=false --passWithNoTests
```
`with:` passes configuration options into a `uses:` action — here, telling
`setup-node` which Node version to install and where to find the lockfile
for caching (speeds up future runs by reusing downloaded packages).

The backend job follows the same shape with Python instead:
```yaml
steps:
  - name: Checkout code
    uses: actions/checkout@v4

  - name: Set up Python
    uses: actions/setup-python@v5
    with:
      python-version: "3.11"

  - name: Install dependencies
    run: pip install -r requirements.txt
```

→ https://docs.github.com/en/actions/writing-workflows/choosing-what-your-workflow-does/finding-and-customizing-actions

---

## 8. Command-line flags in `run:` steps

The `run:` lines execute exactly like typing them in a terminal yourself.
The `--` and flags after it are options for that specific command, not YAML
syntax:

```yaml
run: npm test -- --watchAll=false --passWithNoTests
```
- `--` (npm-specific) means "pass everything after this straight to the
  underlying test script, not to npm itself"
- `--watchAll=false` — Jest normally opens in an interactive "watch mode"
  waiting for file changes; this makes it run once and exit, which is what
  you want in an automated pipeline (no human there to interact with it)
- `--passWithNoTests` — don't fail the whole build if there happen to be
  zero test files yet

```yaml
run: pytest --tb=short -q
```
(this exact line isn't in the current `ci.yml`, but appears in earlier CI
logs) — `--tb=short` shortens error tracebacks, `-q` means quiet/compact
output. Neither changes *what* runs, just how much text gets printed.

---

## Next
[pytest.md](./pytest.md) explains the testing concepts this pipeline is
actually running — `assert`, `TestClient`, and how `test_app.py` works.
