import React, { useState, useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../lib/api";

const MEALS = ["breakfast", "lunch", "dinner"];

export default function RecipeDetail() {
  const { id } = useParams(); // the :id part of /recipes/:id
  const [recipe, setRecipe] = useState(null);
  const [servings, setServings] = useState(null); // null = use the recipe's own default
  const [error, setError] = useState(null);
  const [planDate, setPlanDate] = useState(new Date().toISOString().slice(0, 10));
  const [planMeal, setPlanMeal] = useState("dinner");
  const [notice, setNotice] = useState(null);

  // Refetch when the servings stepper changes: the SERVER does the scaling so
  // there's one source of truth for the maths.
  useEffect(() => {
    api(`/recipes/${id}${servings ? `?servings=${servings}` : ""}`)
      .then(setRecipe)
      .catch((e) => setError(e.message));
  }, [id, servings]);

  async function addToPlan() {
    try {
      await api("/meal-plan", {
        method: "PUT",
        body: { plan_date: planDate, meal: planMeal, recipe_id: Number(id), servings: recipe.servings },
      });
      setNotice(`Added to your plan for ${planDate} (${planMeal}).`);
    } catch (e) {
      setError(e.message);
    }
  }

  if (error) return <div className="page"><p style={{ color: "red" }}>{error}</p><Link to="/recipes" className="btn btn-grey">Back</Link></div>;
  if (!recipe) return <div className="page"><p>Loading…</p></div>;

  const n = recipe.nutrition;
  return (
    <div className="page">
      <h1 className="page-title">{recipe.name}</h1>
      <div className="card detail">
        <div className="stepper">
          Servings:
          <button className="btn btn-grey btn-sm" aria-label="fewer servings" disabled={recipe.servings <= 1}
                  onClick={() => setServings(recipe.servings - 1)}>−</button>
          <strong>{recipe.servings}</strong>
          <button className="btn btn-grey btn-sm" aria-label="more servings"
                  onClick={() => setServings(recipe.servings + 1)}>+</button>
        </div>

        <h3>Nutrition</h3>
        <table className="nutrition">
          <thead><tr><th></th><th>kcal</th><th>Protein</th><th>Carbs</th><th>Fat</th></tr></thead>
          <tbody>
            <tr><td>Per serving</td><td>{n.per_serving.calories}</td><td>{n.per_serving.protein}g</td><td>{n.per_serving.carbs}g</td><td>{n.per_serving.fat}g</td></tr>
            <tr><td>Total ({recipe.servings})</td><td>{n.total.calories}</td><td>{n.total.protein}g</td><td>{n.total.carbs}g</td><td>{n.total.fat}g</td></tr>
          </tbody>
        </table>

        <h3>Ingredients <small>({Math.round(recipe.coverage * 100)}% in your pantry)</small></h3>
        <ul className="ingredients">
          {recipe.ingredients.map((i) => (
            <li key={i.name} className={`ing-${i.status}`}>
              {i.needed}{i.unit && ` ${i.unit}`} {i.name}
              {i.status === "have" && " ✓"}
              {i.status === "partial" && ` — need ${i.missing}${i.unit && ` ${i.unit}`} more`}
              {i.status === "missing" && " — not in pantry"}
            </li>
          ))}
        </ul>

        <h3>Method</h3>
        <ol>{recipe.steps.map((s, k) => <li key={k}>{s}</li>)}</ol>

        <h3>Add to meal plan</h3>
        <div className="form-row">
          <input type="date" value={planDate} onChange={(e) => setPlanDate(e.target.value)} />
          <select value={planMeal} onChange={(e) => setPlanMeal(e.target.value)}>
            {MEALS.map((m) => <option key={m}>{m}</option>)}
          </select>
          <button className="btn btn-green btn-sm" onClick={addToPlan}>Add</button>
        </div>
        {notice && <p style={{ color: "#2e7d32" }}>{notice} <Link to="/plan">View plan</Link></p>}
      </div>
      <Link to="/recipes" className="btn btn-grey">Back to recipes</Link>
    </div>
  );
}
