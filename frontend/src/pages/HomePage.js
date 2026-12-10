import React from "react";
import { Link } from "react-router-dom";

// Menu order follows the app's core loop:
// log food -> find recipes -> plan the week -> buy only what's missing.
const LINKS = [
  ["/pantry", "1. My Pantry", "btn-green"],
  ["/recipes", "2. Find Recipes", "btn-blue"],
  ["/plan", "3. Plan My Week", "btn-orange"],
  ["/grocery", "4. Grocery List", "btn-green"],
  ["/scan", "Photograph Food (AI)", "btn-blue"],
  ["/waste", "Food Waste Tracker", "btn-grey"],
  ["/create", "Quick Note List", "btn-grey"],
  ["/load", "Saved Note Lists", "btn-grey"],
];

export default function HomePage() {
  return (
    <div className="page">
      <h1 className="page-title">
        EatInEatOut
        <br />
        <span style={{ fontSize: "1rem", fontWeight: "normal", color: "#555" }}>
          Cook from what you have. Buy only what's missing.
        </span>
      </h1>

      <div className="nav-buttons">
        {LINKS.map(([to, label, color]) => (
          <Link key={to} to={to} className={`btn ${color}`} style={{ textAlign: "center" }}>{label}</Link>
        ))}
      </div>
    </div>
  );
}
