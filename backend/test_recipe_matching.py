# Unit tests for the pure matching logic in recipes.py (no database needed).
from recipe_matching import names_match, analyse_recipe, to_base, aggregate_missing, scale_nutrition

RECIPE = {"ingredients": [
    {"name": "rice", "quantity": 200, "unit": "g"},
    {"name": "egg", "quantity": 3, "unit": ""},
    {"name": "soy sauce", "quantity": 2, "unit": "tbsp"},
]}


def test_names_match_handles_plurals_and_partials():
    assert names_match("egg", "Eggs")
    assert names_match("chicken", "chicken breast")
    assert names_match("tomato", "tomatoes")
    assert names_match("butter", "peanut butter")  # known trade-off: subset match
    assert not names_match("milk", "oat flour")


def test_unit_conversion():
    assert to_base(1, "kg") == ("mass", 1000)
    assert to_base(2, "tbsp") == ("volume", 30)


def test_full_coverage_when_pantry_has_everything():
    pantry = [{"name": "Rice", "quantity": 1, "unit": "kg"},
              {"name": "Eggs", "quantity": 6, "unit": ""},
              {"name": "Soy sauce", "quantity": 1, "unit": "ml"}]
    a = analyse_recipe(RECIPE, pantry)
    assert a["coverage"] == 1.0 and a["have"] == 3


def test_partial_and_missing_quantities():
    pantry = [{"name": "rice", "quantity": 150, "unit": "g"}]
    a = analyse_recipe(RECIPE, pantry)
    by = {r["name"]: r for r in a["ingredients"]}
    assert by["rice"]["status"] == "partial" and by["rice"]["missing"] == 50
    assert by["egg"]["status"] == "missing" and by["egg"]["missing"] == 3


def test_servings_factor_scales_needs():
    a = analyse_recipe(RECIPE, [], factor=2)
    assert {r["name"]: r["needed"] for r in a["ingredients"]}["rice"] == 400


def test_aggregate_missing_sums_across_recipes():
    a = analyse_recipe(RECIPE, [])
    totals = {m["name"]: m["quantity"] for m in aggregate_missing([a, a])}
    assert totals["rice"] == 400


def test_nutrition_totals():
    n = scale_nutrition({"calories": 300, "protein": 10, "carbs": 40, "fat": 5}, 3)
    assert n["total"]["calories"] == 900
