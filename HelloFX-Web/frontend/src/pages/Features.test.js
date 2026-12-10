// Behavioural Jest tests for the new pages. fetch is mocked with a tiny router
// so each page sees realistic JSON without needing the backend running.
import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import Pantry from "./Pantry";
import Recipes from "./Recipes";
import RecipeDetail from "./RecipeDetail";
import Grocery from "./Grocery";

// routes: { "GET /pantry": data, ... } -> a fake fetch that records every call
function mockFetch(routes) {
  global.fetch = jest.fn((url, opts = {}) => {
    const path = url.replace("http://localhost:5000/api", "").split("?")[0];
    const key = `${opts.method || "GET"} ${path}`;
    if (!(key in routes)) return Promise.resolve({ ok: false, status: 404, json: () => Promise.resolve({ detail: "no mock for " + key }) });
    return Promise.resolve({ ok: true, json: () => Promise.resolve(routes[key]) });
  });
}
const wrap = (ui, path = "/") => render(<MemoryRouter initialEntries={[path]}>{ui}</MemoryRouter>);

afterEach(() => jest.restoreAllMocks());

test("Pantry shows an expiring item with a warning banner and edit/delete buttons", async () => {
  const soon = new Date(Date.now() + 86400000).toISOString().slice(0, 10); // tomorrow
  mockFetch({ "GET /pantry": [{ id: 1, name: "Yoghurt", category: "dairy", quantity: 1, unit: "", expires_at: soon }] });
  wrap(<Pantry />);
  expect(await screen.findByRole("alert")).toHaveTextContent("Yoghurt");
  expect(screen.getByText("Edit")).toBeInTheDocument();
  expect(screen.getByText("Delete")).toBeInTheDocument();
});

test("Pantry Edit button switches the form into edit mode", async () => {
  mockFetch({ "GET /pantry": [{ id: 1, name: "Rice", category: "dry goods", quantity: 2, unit: "kg", expires_at: null }] });
  wrap(<Pantry />);
  fireEvent.click(await screen.findByText("Edit"));
  expect(screen.getByText("Edit Item")).toBeInTheDocument();
  expect(screen.getByDisplayValue("Rice")).toBeInTheDocument();
});

test("Recipes page lists suggestions with pantry coverage", async () => {
  mockFetch({ "GET /recipes/suggestions": [{
    id: 3, name: "Cheese Omelette", tags: ["vegetarian"], coverage: 0.75, have: 3, total: 4,
    missing: ["butter"], uses_expiring: [], nutrition: { per_serving: { calories: 430 } } }] });
  wrap(<Recipes />, "/recipes");
  expect(await screen.findByText("Cheese Omelette")).toBeInTheDocument();
  expect(screen.getByText("You have 3/4 ingredients")).toBeInTheDocument();
  expect(screen.getByText("Missing: butter")).toBeInTheDocument();
});

test("RecipeDetail refetches with ?servings= when + is clicked", async () => {
  const recipe = (s) => ({ id: 1, name: "Pancakes", tags: [], steps: ["Mix."], base_servings: 4, servings: s,
    coverage: 0.5, ingredients: [{ name: "flour", unit: "g", needed: 50 * s, missing: 0, status: "have" }],
    nutrition: { per_serving: { calories: 300, protein: 9, carbs: 40, fat: 10 }, total: { calories: 300 * s, protein: 1, carbs: 1, fat: 1 } } });
  mockFetch({ "GET /recipes/1": recipe(4) });
  wrap(<Routes><Route path="/recipes/:id" element={<RecipeDetail />} /></Routes>, "/recipes/1");
  fireEvent.click(await screen.findByLabelText("more servings"));
  await waitFor(() => expect(global.fetch.mock.calls.some(([u]) => u.includes("servings=5"))).toBe(true));
});

test("Grocery list ticks an item off and PATCHes the server", async () => {
  mockFetch({
    "GET /grocery": [{ id: 7, name: "pitta", quantity: 4, unit: "", checked: false }],
    "PATCH /grocery/7": { message: "updated" },
  });
  wrap(<Grocery />);
  fireEvent.click(await screen.findByRole("checkbox"));
  await waitFor(() => expect(screen.getByRole("checkbox")).toBeChecked());
  const patch = global.fetch.mock.calls.find(([, o]) => o && o.method === "PATCH");
  expect(JSON.parse(patch[1].body)).toEqual({ checked: true });
  expect(screen.getByText("1 of 1 ticked")).toBeInTheDocument();
});
