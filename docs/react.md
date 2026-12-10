# React Basics

Builds on [javascript.md](./javascript.md) — make sure arrow functions,
destructuring, objects/arrays, and `.map()` make sense first. Every section:
what it is, why it exists, a simple example, then the real line from
[Pantry.js](../HelloFX-Web/frontend/src/pages/Pantry.js) that uses it.

---

## 1. What React actually is

Normally, JavaScript updates a webpage by directly grabbing elements and
changing them:
```js
document.getElementById("count").innerText = "5";
```
This gets messy fast on a complex page. React flips the model: instead of
manually updating the page, you describe **what the page should look like
right now, given the current data** — and React figures out the DOM updates
for you.

A **component** is a JavaScript function that returns a description of UI:
```js
function Greeting() {
  return <h1>Hello!</h1>;
}
```
That's it — a component is just a function. `Pantry` in this project is one
big component (a function called `Pantry`), and it happens to render an
entire page.

→ https://react.dev/learn/your-first-component

---

## 2. JSX — writing HTML-like syntax inside JS

The `<h1>Hello!</h1>` above isn't a string — it's **JSX**, a syntax
extension that lets you write HTML-looking markup directly inside
JavaScript. Under the hood, a build tool converts it into plain JS function
calls, but you never have to think about that layer.

Rules that trip people up at first:
```jsx
// You can embed any JS expression using { }
const name = "Fola";
<h1>Hello, {name}!</h1>

// className instead of class (class is a reserved JS word)
<div className="page">

// every tag must be closed, even ones that don't need it in HTML
<input />   // not <input>

// a component can only return ONE root element
return (
  <div>
    <h1>Title</h1>
    <p>Text</p>
  </div>
);
```

**In the project:**
```jsx
<div className="page">
  <h1 className="page-title">My Pantry</h1>
  ...
</div>
```
Everything returned by `Pantry()` is wrapped in one outer `<div>` — that's
the "one root element" rule.

→ https://react.dev/learn/writing-markup-with-jsx

---

## 3. Props — passing data into a component

**Props** ("properties") are how a parent component passes data down to a
child component — like function arguments, but for components.

```jsx
function Greeting({ name }) {
  return <h1>Hello, {name}!</h1>;
}

// used like this:
<Greeting name="Fola" />
```
`{ name }` here is destructuring (from javascript.md section 9) applied to
the props object React passes in automatically.

**In the project:** `Pantry` itself doesn't take any props (it's rendered
as `<Pantry />` with nothing passed in), but it uses a prop-based component
from React Router:
```jsx
<Link to="/" className="btn btn-grey">Back to Main Menu</Link>
```
`to` and `className` are both props being passed into the `Link` component.

→ https://react.dev/learn/passing-props-to-a-component

---

## 4. State — `useState`

**State** is data that a component "remembers" between renders, and which
causes the component to re-render (update the screen) when it changes.
Regular variables don't do this — if you just wrote `let count = 0` inside a
component, changing it wouldn't update the screen.

```jsx
import { useState } from "react";

function Counter() {
  const [count, setCount] = useState(0);
  //     ^current value  ^function to update it   ^initial value

  return (
    <button onClick={() => setCount(count + 1)}>
      Clicked {count} times
    </button>
  );
}
```

Calling `setCount(...)` does two things: updates the stored value, AND tells
React "re-render this component so the screen reflects the new value".
You never modify state directly (`count = 5` — wrong); always go through the
setter function.

**In the project:**
```jsx
const [items, setItems] = useState([]);       // the pantry list
const [loading, setLoading] = useState(true); // is a fetch in progress?
const [error, setError] = useState(null);     // any error message
const [form, setForm] = useState({            // the add-item form's fields
  name: "",
  category: "produce",
  quantity: 1,
  unit: "",
  expires_at: "",
});
```
Four separate pieces of state, each independent. `form` groups 5 related
values into one object (see javascript.md section 7) instead of using 5
separate `useState` calls.

→ https://react.dev/reference/react/useState

---

## 5. Effects — `useEffect`

Sometimes a component needs to do something that isn't about rendering —
like fetching data when the page first loads. That's what `useEffect` is for:
"after rendering, also run this side effect."

```jsx
useEffect(() => {
  console.log("This runs after every render");
});

useEffect(() => {
  console.log("This runs only once, right after the first render");
}, []);   // empty dependency array = run once on mount

useEffect(() => {
  console.log("This runs whenever `count` changes");
}, [count]);
```

The second argument (the array) controls *when* it re-runs. `[]` is the most
common pattern for "load data once when the page opens".

**In the project:**
```jsx
useEffect(() => { fetchItems(); }, []);
```
Runs `fetchItems()` exactly once, right when the `Pantry` component first
appears on screen — this is how the table gets populated without the user
clicking anything.

→ https://react.dev/reference/react/useEffect

---

## 6. Controlled inputs

In plain HTML, an `<input>` manages its own typed value internally. In
React, you usually want state to be the single source of truth instead —
this is called a **controlled component**.

Two things make an input controlled:
```jsx
const [text, setText] = useState("");

<input
  value={text}                                  // what's shown comes from state
  onChange={(e) => setText(e.target.value)}      // typing updates state
/>
```
`e` is the event object the browser gives you when the input changes.
`e.target` is the input element itself; `.value` is whatever's currently
typed in it.

If you set `value=` but forget `onChange=`, the input appears frozen —
React keeps redrawing the old state value every keystroke. If you forget
`value=`, it becomes "uncontrolled" and React loses track of it.

**In the project:**
```jsx
<input
  placeholder="Name (required)"
  value={form.name}
  onChange={(e) => setForm({ ...form, name: e.target.value })}
/>
```
`form.name` (state) controls what's displayed. Every keystroke spreads the
existing `form` object and overwrites just `name` (see javascript.md
section 9 on the spread operator).

`<select>` dropdowns work exactly the same way:
```jsx
<select
  value={form.category}
  onChange={(e) => setForm({ ...form, category: e.target.value })}
>
  <option value="produce">Produce</option>
  ...
</select>
```

→ https://react.dev/reference/react-dom/components/input
→ https://www.geeksforgeeks.org/what-is-controlled-and-uncontrolled-component-in-reactjs/

---

## 7. Conditional rendering

You often want to show different things depending on state. Three common
patterns:

**`&&`** — show something only if a condition is true (renders nothing if
false, because React skips rendering `false`):
```jsx
{isLoggedIn && <p>Welcome back!</p>}
```

**Ternary** — show one of two things:
```jsx
{isLoggedIn ? <p>Welcome back!</p> : <p>Please log in</p>}
```

**Early return** — skip rendering the rest entirely:
```jsx
if (!data) return <p>Loading...</p>;
```

**In the project:**
```jsx
{loading && <p>Loading…</p>}
{error   && <p style={{ color: "red" }}>{error}</p>}

{!loading && !error && items.length === 0 && (
  <p style={{ color: "#777" }}>No items in your pantry yet.</p>
)}

{!loading && !error && items.length > 0 && (
  <table>...</table>
)}
```
Four different UI states, each guarded by its own `&&` condition, so exactly
one of them shows at a time depending on `loading`, `error`, and whether
`items` is empty.

→ https://react.dev/learn/conditional-rendering

---

## 8. Rendering lists — `.map()` and the `key` prop

To render a list of components from an array, use `.map()` (from
javascript.md section 5) to turn each array item into a piece of JSX.

```jsx
const fruits = ["apple", "banana", "cherry"];

<ul>
  {fruits.map((fruit) => (
    <li key={fruit}>{fruit}</li>
  ))}
</ul>
```

**Why `key` is required:** React uses `key` to track which list item is
which between re-renders (e.g. so it knows item 3 was deleted, rather than
re-rendering everything from scratch). It must be unique per item, and
stable — don't use the array index if the list can reorder or have items
removed from the middle.

**In the project:**
```jsx
{items.map((item) => (
  <tr key={item.id}>
    <td>{item.name}</td>
    <td>{item.category}</td>
    <td>{item.quantity}</td>
    <td>{item.unit}</td>
    <td>{item.expires_at ?? "—"}</td>
  </tr>
))}
```
`item.id` (the database primary key) is used as the `key` — a good choice
because it's unique and never changes for a given row, unlike the array
index which would shift if an item were deleted from the middle.

→ https://react.dev/learn/rendering-lists

---

## 9. Event handlers, and passing a function vs calling it

An event handler is a function that runs in response to a user action
(click, change, submit, etc.). The critical rule: **pass the function
itself, don't call it.**

```jsx
// CORRECT — React calls this when clicked
<button onClick={handleClick}>Click me</button>

// WRONG — this calls handleClick() immediately during render,
// then sets onClick to whatever handleClick() returns (probably undefined)
<button onClick={handleClick()}>Click me</button>

// CORRECT — an inline arrow function that calls handleClick when clicked,
// needed when you want to pass an argument
<button onClick={() => handleClick(item.id)}>Delete</button>
```

**In the project:**
```jsx
<button onClick={addItem}>Add to Pantry</button>
```
`addItem` (no parentheses) is passed as a reference. React stores it and
calls it later, exactly once, when the button is actually clicked.

→ https://react.dev/learn/responding-to-events

---

## 10. `react-router-dom` — `Link`, routes, and navigation

A single-page React app doesn't reload the whole page when you "navigate" —
`react-router-dom` swaps out which component is shown based on the URL.

```jsx
import { BrowserRouter, Routes, Route, Link } from "react-router-dom";

<BrowserRouter>
  <Routes>
    <Route path="/" element={<Home />} />
    <Route path="/pantry" element={<Pantry />} />
  </Routes>
</BrowserRouter>
```
`<Link to="/pantry">` works like `<a href="/pantry">` but without a full
page reload — React just swaps the component shown.

**In the project ([App.js](../HelloFX-Web/frontend/src/App.js)):**
```jsx
<Route path="/pantry" element={<Pantry />} />
```
This is why visiting `/pantry` in the browser renders the `Pantry` component.

**In [Pantry.js](../HelloFX-Web/frontend/src/pages/Pantry.js):**
```jsx
<Link to="/" className="btn btn-grey">Back to Main Menu</Link>
```
Clicking this navigates back to `Home` without reloading the whole page.

→ https://reactrouter.com/en/main/start/tutorial

---

## Next
Now that you've got JS + React fundamentals, [python.md](./python.md) covers
the backend side — same "simple example → project example" structure.
