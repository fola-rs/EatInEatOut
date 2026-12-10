import React from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import Home from "./pages/Home";
import CreateList from "./pages/CreateList";
import LoadList from "./pages/LoadList";
import Pantry from "./pages/Pantry";
import Recipes from "./pages/Recipes";
import RecipeDetail from "./pages/RecipeDetail";
import MealPlan from "./pages/MealPlan";
import Grocery from "./pages/Grocery";
import Waste from "./pages/Waste";
import Scan from "./pages/Scan";

// Each <Route> maps a URL to a page component. ":id" is a URL parameter that
// RecipeDetail reads with useParams().
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/create" element={<CreateList />} />
        <Route path="/load" element={<LoadList />} />
        <Route path="/pantry" element={<Pantry />} />
        <Route path="/recipes" element={<Recipes />} />
        <Route path="/recipes/:id" element={<RecipeDetail />} />
        <Route path="/plan" element={<MealPlan />} />
        <Route path="/grocery" element={<Grocery />} />
        <Route path="/waste" element={<Waste />} />
        <Route path="/scan" element={<Scan />} />
      </Routes>
    </BrowserRouter>
  );
}
