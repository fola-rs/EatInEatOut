import React from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import HomePage from "./pages/HomePage";
import CreateNoteList from "./pages/CreateNoteList";
import SavedNoteLists from "./pages/SavedNoteLists";
import Pantry from "./pages/Pantry";
import RecipeSearch from "./pages/RecipeSearch";
import RecipeDetail from "./pages/RecipeDetail";
import MealPlan from "./pages/MealPlan";
import GroceryList from "./pages/GroceryList";
import WasteTracker from "./pages/WasteTracker";
import ScanFood from "./pages/ScanFood";

// Each <Route> maps a URL to a page component. ":id" is a URL parameter that
// RecipeDetail reads with useParams().
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/create" element={<CreateNoteList />} />
        <Route path="/load" element={<SavedNoteLists />} />
        <Route path="/pantry" element={<Pantry />} />
        <Route path="/recipes" element={<RecipeSearch />} />
        <Route path="/recipes/:id" element={<RecipeDetail />} />
        <Route path="/plan" element={<MealPlan />} />
        <Route path="/grocery" element={<GroceryList />} />
        <Route path="/waste" element={<WasteTracker />} />
        <Route path="/scan" element={<ScanFood />} />
      </Routes>
    </BrowserRouter>
  );
}
