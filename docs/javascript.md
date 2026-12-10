# JavaScript Basics

This walks through the JavaScript ideas you actually need for this project,
starting from the basics and building up gradually. Each idea gets a plain
explanation, a small unrelated example, and then a look at the real line
from [Pantry.js](../HelloFX-Web/frontend/src/pages/Pantry.js) where it
shows up. Read it in order the first time through — later parts lean on
earlier ones.

## Data types

JavaScript only has a handful of basic kinds of value, and it helps to
know them by name because a lot of everyday bugs come from mixing them up
without realising it.

Strings are text, always wrapped in quotes or backticks, like `"hello"`.
Numbers are just numbers — JavaScript doesn't separate whole numbers from
decimals the way some languages do, so `42` and `3.14` are both just
"number". Then there's `true` and `false` for booleans, and two different
ways of saying "nothing": `null`, which means someone deliberately set a
value to empty, and `undefined`, which means nothing was ever set in the
first place. Beyond that, an array like `[1, 2, 3]` is an ordered list,
and an object like `{ a: 1 }` groups values under names.

If you're ever unsure what you're holding, `typeof` will tell you:

```js
typeof "hi";      // "string"
typeof 42;        // "number"
typeof undefined; // "undefined"
```

The `null` vs `undefined` distinction actually matters in this project. In
the pantry data you'll see `expires_at: null` — that's the backend
explicitly saying "this item has no expiry date, and that's intentional."
That's different from a variable nobody ever assigned, which JavaScript
quietly labels `undefined` on its own. Knowing which one you're looking at
tells you whether it was a deliberate choice or something missing.

Further reading: https://www.w3schools.com/js/js_datatypes.asp

## Variables: let, const, and var

Declaring a variable with `let` means you can reassign it later; `const`
means you can't.

```js
let count = 1;
count = 2;           // fine, let allows this

const name = "Fola";
name = "Bob";         // error — const doesn't allow reassignment
```

There's an older keyword, `var`, that still works but has scoping rules
that trip people up, so it's best left alone in new code.

One thing worth knowing early: `const` only stops you reassigning the
variable itself. If it's holding an object, you can still change what's
inside that object freely.

```js
const form = { name: "" };
form.name = "eggs";       // fine — you're not reassigning form
form = { name: "eggs" };  // this would error
```

A reasonable habit is to default to `const` everywhere, and only switch to
`let` once you know a variable's value will need to change later —
something like a counter, or the `loading` flag in this project's state.

In the project, `const API = "http://localhost:5000/api";` never changes
once it's set, so `const` fits. Compare that to
`const [items, setItems] = useState([]);` — `items` itself is never
reassigned directly either; instead, calling `setItems(...)` gives you a
fresh array each time.

Further reading: https://www.w3schools.com/js/js_let.asp

## Comparison, logic, and truthy or falsy values

When comparing two values, reach for `===` and `!==` rather than `==` and
`!=`. The double-equals versions try to convert types before comparing,
which leads to results like `5 == "5"` being `true` even though one side
is a number and the other is text. The triple-equals versions check the
type too, so they behave the way you'd expect.

Logical operators work about how you'd guess: `&&` needs both sides to be
true, `||` needs just one, and `!` flips a value.

There's also an idea called truthy and falsy — in a condition, every value
gets treated as either true-ish or false-ish, even if it isn't literally a
boolean. The falsy ones are `false`, `0`, an empty string `""`, `null`,
`undefined`, and `NaN`. Everything else counts as truthy, including things
that might surprise you, like an empty array.

You'll see this pattern constantly once you get into React:

```js
{loading && <p>Loading…</p>}
```

The JavaScript behind this is just: if `loading` is truthy, evaluate and
show whatever comes after `&&`; if it's falsy, show nothing at all. It
looks unusual the first time, but it's really just a compact if-statement.
[react.md](./react.md) covers why this pattern is so common in JSX.

Further reading: https://www.w3schools.com/js/js_comparisons.asp and
https://www.geeksforgeeks.org/javascript-truthy-and-falsy-values/

## Conditionals and the ternary shortcut

Regular `if`/`else if`/`else` works the way you'd expect from any language:

```js
if (age >= 18) {
  console.log("adult");
} else if (age >= 13) {
  console.log("teen");
} else {
  console.log("child");
}
```

For simple cases, a ternary condenses that down into one line that
returns a value directly: `const label = age >= 18 ? "adult" : "minor";`.
You'll end up writing plenty of these inside JSX, for things like showing
`{loading ? "Loading..." : "Add to Pantry"}` on a button.

Further reading: https://www.w3schools.com/js/js_if_else.asp

## Loops, and the array methods you'll actually use

A classic loop looks like `for (let i = 0; i < 3; i++) { ... }`, counting
up and running the block each time. You'll see this shape less often than
you might expect, though, because modern JavaScript leans heavily on array
methods instead.

The one you'll use constantly is `.map()`, which takes every item in an
array and turns it into something new, returning a fresh array of the
same length:

```js
const numbers = [1, 2, 3];
const doubled = numbers.map((n) => n * 2);   // [2, 4, 6]
```

`.filter()` is similar but keeps only the items that pass a test, so the
result can be shorter than the original. `.forEach()` just runs some code
for every item without giving you a new array back, which is fine when
you don't need one.

This project's whole pantry table comes from one `.map()` call:

```js
{items.map((item) => (
  <tr key={item.id}>
    <td>{item.name}</td>
  </tr>
))}
```

It takes the `items` array — the pantry data from the backend — and turns
each entry into one table row. This is the standard way lists get
rendered in React, so it's worth getting comfortable with early.

Further reading: https://www.w3schools.com/jsref/jsref_map.asp and
https://www.geeksforgeeks.org/javascript-array-methods/

## Functions and arrow functions

A function is just a named, reusable chunk of code. You can write one the
classic way, or as an arrow function, which is shorter and especially
handy when you're passing a function somewhere as an argument.

```js
function add(a, b) {
  return a + b;
}

const add = (a, b) => a + b;   // same thing, shorter
```

Arrow functions show up constantly as callbacks — a function you hand to
something else, to be run later, usually in response to some event:

```js
button.addEventListener("click", () => {
  console.log("clicked!");
});
```

In `Pantry.js`, you'll see both styles side by side:
`async function fetchItems() { ... }` is a normal declaration, while
`onChange={(e) => setForm({ ...form, name: e.target.value })}` is an
arrow function passed straight into a prop. One detail worth catching
early: `<button onClick={addItem}>` passes the function itself, so React
can call it later when the click happens. Writing `onClick={addItem()}`
instead would call it immediately during render, which isn't what you want.

Further reading: https://www.w3schools.com/js/js_functions.asp and
https://www.w3schools.com/js/js_arrow_function.asp

## Objects and arrays, a little deeper

An object groups related values together under names you choose:

```js
const person = { name: "Fola", age: 20 };
person.name;        // "Fola" — dot notation
person["name"];      // "Fola" — same thing, useful when the key is a variable
```

An array, meanwhile, is just an ordered list: `const fruits = ["apple",
"banana"]`, accessed by position starting at zero, so `fruits[0]` is
`"apple"`. Arrays often hold objects, which is exactly the shape most API
data arrives in — a list of pantry items, each one an object with its own
fields.

This project's form state groups related values into one object rather
than scattering them across separate variables:

```js
const [form, setForm] = useState({
  name: "",
  category: "produce",
  quantity: 1,
  unit: "",
  expires_at: "",
});
```

It's easier to reset all at once, and easier to send the whole thing to
the backend in a single request. The `items` array, by contrast, holds a
list of those pantry objects — one per row shown in the table.

Further reading: https://www.w3schools.com/js/js_objects.asp and
https://www.w3schools.com/js/js_arrays.asp

## Template literals

Backtick strings let you drop variables straight into text using
`${...}`, which reads more naturally than gluing strings together with
`+`.

```js
const name = "Fola";
console.log(`Hello, ${name}!`);
```

The project builds its API URL exactly this way — `await fetch(\`${API}/pantry\`);`
inserts the `API` constant into the template to produce
`"http://localhost:5000/api/pantry"`. Anything inside `${}` gets evaluated
as JavaScript first, then converted to text.

Further reading: https://www.w3schools.com/js/js_string_templates.asp

## Destructuring and the spread operator

Destructuring pulls values out of an object or array into their own named
variables, which saves you writing `person.name` over and over:

```js
const person = { name: "Fola", age: 20 };
const { name, age } = person;
```

The spread operator, `...`, does roughly the opposite — it copies
everything out of an object into a new one, which is handy when you want
to update just one field while keeping the rest untouched:

```js
const person = { name: "Fola", age: 20 };
const updated = { ...person, age: 21 };  // only age changes
```

This exact pattern is how the pantry form stays in sync as you type:

```js
onChange={(e) => setForm({ ...form, name: e.target.value })}
```

It copies every field currently in `form` — category, quantity, unit,
expiry — and overwrites just `name` with whatever was typed. Leaving out
`...form` here is a very common React mistake, because the other four
fields would quietly get wiped out instead of preserved.

Further reading: https://www.w3schools.com/js/js_destructuring.asp and
https://www.geeksforgeeks.org/es6-spread-operator/

## Async, await, and promises

Some things take time to finish — a network request being the obvious one
— and JavaScript represents that waiting with something called a promise:
a value that doesn't exist yet, but will eventually resolve into
something real. `async`/`await` is a cleaner way of working with promises
than chaining `.then()` calls everywhere.

```js
async function run() {
  console.log("start");
  await waitOneSecond();
  console.log("one second later");
}
```

Any function that uses `await` inside it needs to be marked `async`
itself, otherwise it won't parse. For handling things that might go
wrong, `try`/`catch`/`finally` wraps around the risky part:

```js
try {
  await somethingThatMightFail();
} catch (err) {
  console.log("It failed:", err.message);
} finally {
  console.log("this runs regardless of success or failure");
}
```

The project's `fetchItems` function puts all of this together — it
awaits the network request, awaits the parsing of the response body, and
uses `try`/`catch`/`finally` to handle whatever might go wrong along the
way, always turning off the loading spinner at the end no matter what
happened.

Further reading: https://www.w3schools.com/js/js_async.asp and
https://www.geeksforgeeks.org/javascript-promises/

## Making requests with fetch

`fetch()` sends a request to a URL and hands you back a promise for the
response. Reading data looks like this:

```js
const res = await fetch("https://example.com/data");
const data = await res.json();
```

Sending data along with the request means passing a second argument with
the method, some headers describing the format, and the actual data:

```js
await fetch("https://example.com/data", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ name: "eggs" }),
});
```

That's essentially the whole shape of both `fetchItems` and `addItem` in
this project — one reads from `/api/pantry` with a plain `fetch`, the
other sends a `POST` with the form data attached as the body. One quirk
worth knowing: `fetch` doesn't treat a 404 or 500 response as an error on
its own, so you have to check `res.ok` yourself, which is exactly why the
project does `if (!res.ok) throw new Error(...)` right after the request.

Further reading: https://www.w3schools.com/js/js_api_fetch.asp

## JSON.stringify and JSON.parse

Objects can't travel across a network as-is; they need to become plain
text first, then get turned back into an object on the receiving end.
`JSON.stringify` handles the first direction, `JSON.parse` the second.

```js
JSON.stringify({ name: "eggs" });   // '{"name":"eggs"}'
JSON.parse('{"a":1}');              // { a: 1 }
```

`res.json()`, already seen in the fetch examples above, is really just a
shortcut that reads the response text and runs `JSON.parse` on it
automatically. In the project, `body: JSON.stringify(form)` is what turns
the form object into text so the backend can receive it and parse it back
into a Python dictionary on its side.

Further reading: https://www.w3schools.com/js/js_json_stringify.asp

## Nullish coalescing

The `??` operator gives you a fallback value, but only when the left side
is specifically `null` or `undefined` — unlike `||`, which also kicks in
for other falsy values like `0` or an empty string, which can cause
subtle bugs.

```js
null ?? "default";   // "default"
0 ?? "default";        // 0 — kept, because 0 isn't null or undefined
0 || "default";        // "default" — || wrongly treats 0 as missing
```

The pantry table uses this to show a dash when there's no expiry date:
`<td>{item.expires_at ?? "—"}</td>`. If `expires_at` is `null`, the dash
shows; otherwise the real date does. `??` is the more precise tool here
than `||`, even though in this particular case they'd behave the same.

Further reading: https://www.geeksforgeeks.org/nullish-coalescing-operator-in-javascript/

## Modules: import and export

Code gets split across files, and `export`/`import` is how one file
shares something with another. A default export is for when a file
really only has one main thing to offer:

```js
// Pantry.js
export default function Pantry() { ... }

// App.js
import Pantry from "./pages/Pantry";
```

At the top of `Pantry.js`, you'll see both a default import and some
named ones together:

```js
import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
```

`React` is the default export of the `react` package, while
`useState`/`useEffect` are named exports from that same package, which is
why they're wrapped in curly braces. `Pantry` itself is this file's
default export, which is exactly how `App.js` is able to write
`import Pantry from "./pages/Pantry"` without any curly braces.

Further reading: https://www.w3schools.com/js/js_es6.asp and
https://www.geeksforgeeks.org/javascript-modules/

---

Once these feel familiar, [react.md](./react.md) is the natural next
stop — it leans directly on arrow functions, destructuring, objects, and
`.map()` from here.

