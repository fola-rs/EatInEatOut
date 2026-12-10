# Python Basics

True fundamentals first, then real lines from
[app.py](../HelloFX-Web/backend/app.py) that use them. Every section: what it
is, why it exists, a simple example, then the project example. Python is a
different language from JS — don't assume the syntax carries over, even
though some concepts (variables, functions) are the same idea.

---

## 1. Data types and variables

```python
"hello"        # string
42             # int
3.14           # float
True, False    # booleans — capitalised, unlike JS's true/false
None           # Python's "nothing" — equivalent to JS's null
[1, 2, 3]      # list — like a JS array
{"a": 1}       # dict — like a JS object
```

No `let`/`const` in Python — just assign:
```python
name = "Fola"
name = "Bob"    # reassigning is always allowed, no error
```

Python uses **indentation** (spaces) instead of `{ }` to mark code blocks.
This isn't a style choice — it's required syntax:
```python
def greet():
    print("hello")   # must be indented — this is INSIDE the function
print("done")         # not indented — this is OUTSIDE the function
```

**In the project:**
```python
DB_PATH = os.path.join(os.path.dirname(__file__), "grocery.db")
```
A module-level variable — Python doesn't need `const`, this is just how
values are stored, by convention using ALL_CAPS for values that shouldn't change.

→ https://www.w3schools.com/python/python_variables.asp
→ https://www.geeksforgeeks.org/python-indentation/

---

## 2. Functions

```python
def add(a, b):
    return a + b

add(2, 3)   # 5
```

Default parameter values:
```python
def greet(name="World"):
    return f"Hello, {name}"

greet()          # "Hello, World"
greet("Fola")    # "Hello, Fola"
```

**In the project:**
```python
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
```
A plain function, no parameters, returns a database connection object.

→ https://www.w3schools.com/python/python_functions.asp

---

## 3. f-strings (string formatting)

Python's equivalent of JS template literals:
```python
name = "Fola"
print(f"Hello, {name}!")    # "Hello, Fola!"

# vs the old way:
print("Hello, " + name + "!")
```

**In the project:**
```python
added_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
```
This particular line uses `.strftime()` (a datetime formatting method) rather
than an f-string, but you'll see f-strings elsewhere in Python code for
building strings with variables inside them.

→ https://www.w3schools.com/python/python_string_formatting.asp

---

## 4. Lists and dicts (Python's arrays and objects)

**Lists** — ordered, like JS arrays:
```python
fruits = ["apple", "banana", "cherry"]
fruits[0]          # "apple" — zero-indexed, same as JS
fruits.append("date")
len(fruits)         # 4 — len() is a function, not a .length property
```

**Dicts** — key/value pairs, like JS objects:
```python
person = {"name": "Fola", "age": 20}
person["name"]        # "Fola" — Python always uses bracket notation for dicts
                       # (no dot notation like JS's person.name)
person["email"] = "x"  # adding a new key
```

**List comprehension** — a compact way to build a new list from an existing
one (Python's version of JS's `.map()`/`.filter()`):
```python
numbers = [1, 2, 3, 4]
doubled = [n * 2 for n in numbers]           # [2, 4, 6, 8]  — like .map()
evens   = [n for n in numbers if n % 2 == 0]  # [2, 4]        — like .filter()
```

**In the project:**
```python
return [dict(r) for r in rows]
```
This is a list comprehension: for every row `r` returned by the database
query, convert it to a plain dict, and collect all of them into a list.
Equivalent JS would be `rows.map((r) => ({...r}))`.

→ https://www.w3schools.com/python/python_lists.asp
→ https://www.w3schools.com/python/python_dictionaries.asp
→ https://www.geeksforgeeks.org/python-list-comprehension/

---

## 5. Conditionals and comparison

```python
age = 20

if age >= 18:
    print("adult")
elif age >= 13:     # note: "elif", not "else if"
    print("teen")
else:
    print("child")
```

Comparison: `==` and `!=` work the same as JS's `===`/`!==` — Python doesn't
have a separate "loose equality" operator, so there's no `==` trap like in JS.

```python
5 == 5        # True
5 == "5"      # False — different types, no auto-conversion
not True      # False
True and False  # False
True or False   # True
```

**In the project:**
```python
if not title or not content:
    raise HTTPException(status_code=400, detail="Title and content are required")
```
`not title` is `True` if `title` is an empty string (empty strings are
falsy in Python too, similar to JS).

→ https://www.w3schools.com/python/python_conditions.asp

---

## 6. `import` — using other files and libraries

```python
import os                      # brings in the whole os module
from typing import Optional    # brings in just one name from a module

os.getenv("SOME_KEY")          # used as os.something
Optional[str]                  # used directly, no prefix needed
```

**In the project:**
```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import sqlite3
import os
```
`FastAPI`, `HTTPException`, `BaseModel`, `Optional` are all named imports —
brought in directly. `sqlite3` and `os` are imported as whole modules, so
you call `sqlite3.connect(...)` and `os.path.join(...)`.

→ https://www.w3schools.com/python/python_modules.asp

---

## 7. Classes and Pydantic models

A **class** is a blueprint for creating objects with a defined shape. Full
Python classes have a lot of syntax, but FastAPI mostly needs you to
understand **Pydantic models** — classes that describe "what fields this
data must have, and what type each one is":

```python
from pydantic import BaseModel

class Person(BaseModel):
    name: str
    age: int
```
`name: str` is a **type hint** — it tells Python (and FastAPI) that `name`
must be a string. FastAPI uses these hints to automatically validate
incoming request data — if a request is missing `name`, or sends `age` as
text instead of a number, FastAPI rejects it before your function even runs.

**In the project:**
```python
class PantryItemCreate(BaseModel):
    name: str
    category: str = "other"          # default value if not provided
    quantity: float = 1
    unit: str = ""
    expires_at: Optional[str] = None  # Optional means this field can be None
```
`Optional[str]` means "a string, or `None`" — used for `expires_at` because
not every pantry item has an expiry date. This model becomes the required
shape of the JSON body for `POST /api/pantry`.

→ https://docs.pydantic.dev/latest/concepts/models/
→ https://www.w3schools.com/python/python_classes.asp

---

## 8. Decorators — `@app.get(...)` and friends

A **decorator** is a function that wraps another function to add behaviour,
written with `@` directly above a function definition. You don't need to
know how to *write* decorators yet — just recognise the pattern: "this
route function is being registered with FastAPI."

```python
@app.get("/hello")
def say_hello():
    return {"message": "hi"}
```
This tells FastAPI: "when a GET request comes in to `/hello`, run
`say_hello()` and send back whatever it returns as JSON."

**In the project:**
```python
@app.get("/api/pantry")
def get_pantry_items():
    ...

@app.post("/api/pantry", status_code=201)
def create_pantry_item(data: PantryItemCreate):
    ...

@app.put("/api/pantry/{item_id}")
def update_pantry_item(item_id: int, data: PantryItemUpdate):
    ...

@app.delete("/api/pantry/{item_id}")
def delete_pantry_item(item_id: int):
    ...
```
Four routes, one per HTTP method. `{item_id}` in the path is a **path
parameter** — FastAPI extracts it from the URL and passes it into the
function as the `item_id: int` argument, automatically converting it from
text to an integer (and rejecting the request if it isn't a valid number).

→ https://www.geeksforgeeks.org/decorators-in-python/
→ https://fastapi.tiangolo.com/tutorial/path-params/

---

## 9. `async def` — asynchronous functions in Python

Just like JS's `async`/`await` (javascript.md section 10), Python has
`async def` for functions that might need to pause and wait (e.g. for a
network call or database query) without blocking everything else.

```python
async def fetch_data():
    result = await some_slow_operation()
    return result
```

**In the project:**
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield
```
This particular function isn't `async` because it's doing anything slow —
it's `async` because FastAPI's `lifespan` system requires it. `yield`
splits the function into "run this before the app starts" (before `yield`)
and "run this after the app shuts down" (after `yield`, if anything were
there). Most of your actual route functions in this project (`get_pantry_items`,
etc.) are plain `def`, not `async def`, because sqlite3 queries here are
fast enough not to need it.

→ https://www.w3schools.com/python/python_functions.asp (concept transfers,
Python-specific async isn't on W3Schools — see below)
→ https://fastapi.tiangolo.com/async/

---

## 10. `with` — context managers

Some resources (files, database connections, network clients) need explicit
"setup" and "cleanup" steps. `with` handles both automatically, even if an
error happens in between.

```python
with open("file.txt") as f:
    contents = f.read()
# file is automatically closed here, even if read() raised an error
```

**In this project's test suite** ([test_app.py](../HelloFX-Web/backend/test_app.py)):
```python
with TestClient(app) as client:
    response = client.get("/api/pantry")
```
`with` here properly starts the FastAPI app (triggering the `lifespan`
function above, which creates the database tables) before the test runs,
and shuts it down cleanly afterward.

Note: `app.py` itself manages the database connection manually instead
(`conn = get_db()` ... `conn.close()`) rather than using `with` — both
approaches exist in real code, but `with` is generally the safer pattern
since cleanup happens automatically even if an error occurs first.

→ https://www.geeksforgeeks.org/context-manager-in-python/

---

## 11. Exceptions — `raise` and `try`/`except`

```python
def divide(a, b):
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b

try:
    divide(1, 0)
except ValueError as e:
    print(f"Error: {e}")
```

FastAPI has a special exception for API errors: `HTTPException`, which
automatically turns into a proper HTTP error response with a status code.

**In the project:**
```python
if not title or not content:
    raise HTTPException(status_code=400, detail="Title and content are required")
```
Raising this inside a route function stops execution immediately and sends
back a `400 Bad Request` response with that message as the body — the
frontend's `if (!res.ok) throw new Error(...)` (javascript.md section 11) is
what catches this on the other end.

→ https://www.w3schools.com/python/python_try_except.asp
→ https://fastapi.tiangolo.com/tutorial/handling-errors/

---

## Next
[yaml-github-actions.md](./yaml-github-actions.md) covers the CI pipeline
config — a very different kind of syntax from either JS or Python.
