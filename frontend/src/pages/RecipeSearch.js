import React, { useState, useEffect } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../lib/api";

const DIETS = ["", "vegetarian", "vegan", "gluten-free", "dairy-free"];

// Two modes on one page:
//   "Suggested" – ranked by what your pantry already covers
//   "Search"    – free-text search over recipe names and ingredients
export default function RecipeSearch() {
  const [params] = useSearchParams(); // ?use=expiring comes from the pantry banner link
  const [mode, setMode] = useState("suggested");
  const [query, setQuery] = useState("");
  const [diet, setDiet] = useState("");
  const [recipes, setRecipes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Re-fetch whenever the mode, search text or diet filter changes.
  useEffect(() => {
    let cancelled = false; // ignore stale responses if the user keeps typing
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const qs = new URLSearchParams();
        if (diet) qs.set("diet", diet);
        if (mode === "search" && query) qs.set("q", query);
        const path = mode === "suggested" ? "/recipes/suggestions" : "/recipes";
        const data = await api(`${path}?${qs}`);
        if (!cancelled) setRecipes(data);
      } catch (err) {
        if (!cancelled) setError(err.message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; }; // cleanup runs before the next effect
  }, [mode, query, diet]);

  const onlyExpiring = params.get("use") === "expiring";
  const shown = onlyExpiring && mode === "suggested"
    ? recipes.filter((r) => r.uses_expiring && r.uses_expiring.length > 0)
    : recipes;

  return (
    <div className="page">
      <h1 className="page-title">Recipes</h1>

      <div className="card form-row">
        <button className={`btn btn-sm ${mode === "suggested" ? "btn-green" : "btn-grey"}`} onClick={() => setMode("suggested")}>
          Suggested for my pantry
        </button>
        <button className={`btn btn-sm ${mode === "search" ? "btn-green" : "btn-grey"}`} onClick={() => setMode("search")}>
          Search
        </button>
        {mode === "search" && (
          <input
            placeholder="Recipe or ingredient, e.g. chicken"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        )}
        <select aria-label="Dietary filter" value={diet} onChange={(e) => setDiet(e.target.value)}>
          {DIETS.map((d) => <option key={d} value={d}>{d || "Any diet"}</option>)}
        </select>
      </div>

      {onlyExpiring && mode === "suggested" && (
        <div className="banner banner-warn">Showing recipes that use up food expiring soon.</div>
      )}
      {loading && <p>Loading…</p>}
      {error && <p style={{ color: "red" }}>{error}</p>}
      {!loading && !error && shown.length === 0 && <p style={{ color: "#777" }}>No recipes found.</p>}

      <div className="recipe-grid">
        {shown.map((r) => (
          <Link key={r.id} to={`/recipes/${r.id}`} className="card recipe-card">
            <h3>{r.name}</h3>
            <div className="tags">{r.tags.map((t) => <span key={t} className="tag">{t}</span>)}</div>
            {/* Suggestions carry coverage info; plain search results do not */}
            {r.coverage !== undefined && (
              <>
                <div className="meter"><div style={{ width: `${Math.round(r.coverage * 100)}%` }} /></div>
                <small>You have {r.have}/{r.total} ingredients</small>
                {r.missing.length > 0 && <small className="muted">Missing: {r.missing.join(", ")}</small>}
                {r.uses_expiring.length > 0 && (
                  <small className="badge badge-soon">Uses up: {r.uses_expiring.join(", ")}</small>
                )}
              </>
            )}
            <small>{Math.round(r.nutrition.per_serving?.calories ?? r.nutrition.calories)} kcal / serving</small>
          </Link>
        ))}
      </div>

      <div style={{ marginTop: 24 }}><Link to="/" className="btn btn-grey">Back to Main Menu</Link></div>
    </div>
  );
}
