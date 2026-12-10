"""Seed recipes bundled with the app (so it works offline, no API key).

Each recipe:  (name, servings, tags, [(ingredient, qty, unit), ...],
               nutrition PER SERVING (kcal, protein_g, carbs_g, fat_g), steps)

Units are deliberately limited to  g | ml | "" (a count) | tsp | tbsp  so the
quantity maths in recipes.py stays simple.  Tags drive the dietary filters:
vegetarian, vegan, gluten-free, dairy-free.
"""

R = []

def add(name, servings, tags, ings, nutrition, steps):
    R.append({
        "name": name, "servings": servings, "tags": tags,
        "ingredients": [{"name": n, "quantity": q, "unit": u} for n, q, u in ings],
        "nutrition": dict(zip(("calories", "protein", "carbs", "fat"), nutrition)),
        "steps": steps,
    })

V, VG, GF, DF = "vegetarian", "vegan", "gluten-free", "dairy-free"

add("Scrambled Eggs on Toast", 2, [V], [("egg", 4, ""), ("bread", 4, ""), ("butter", 20, "g"), ("milk", 40, "ml"), ("salt", 1, "tsp")],
    (380, 20, 28, 20), ["Whisk eggs with milk and salt.", "Melt butter in a pan on low heat.", "Stir eggs gently until just set.", "Serve on toasted bread."])
add("Tomato Pasta", 4, [VG, DF], [("pasta", 400, "g"), ("tomato", 6, ""), ("onion", 1, ""), ("garlic", 3, ""), ("olive oil", 2, "tbsp"), ("salt", 1, "tsp")],
    (440, 14, 84, 8), ["Boil pasta in salted water.", "Fry chopped onion and garlic in oil.", "Add chopped tomatoes, simmer 15 min.", "Toss with drained pasta."])
add("Chicken Fried Rice", 3, [DF], [("chicken breast", 300, "g"), ("rice", 300, "g"), ("egg", 2, ""), ("carrot", 2, ""), ("peas", 100, "g"), ("soy sauce", 3, "tbsp"), ("garlic", 2, "")],
    (520, 34, 62, 14), ["Cook rice and let it cool.", "Stir-fry diced chicken until cooked.", "Add carrot, peas and garlic.", "Push aside, scramble the eggs, then mix everything with the rice and soy sauce."])
add("Vegetable Stir Fry", 2, [VG, DF], [("broccoli", 200, "g"), ("bell pepper", 2, ""), ("carrot", 1, ""), ("soy sauce", 2, "tbsp"), ("garlic", 2, ""), ("rice", 200, "g"), ("olive oil", 1, "tbsp")],
    (410, 11, 72, 9), ["Cook rice.", "Heat oil, stir-fry garlic then the chopped vegetables for 5 min.", "Add soy sauce and serve over rice."])
add("Cheese Omelette", 1, [V, GF], [("egg", 3, ""), ("cheese", 40, "g"), ("butter", 10, "g"), ("salt", 1, "tsp")],
    (430, 28, 2, 34), ["Beat eggs with salt.", "Melt butter, pour in eggs.", "Add cheese, fold and serve."])
add("Pancakes", 4, [V], [("flour", 200, "g"), ("milk", 300, "ml"), ("egg", 2, ""), ("sugar", 2, "tbsp"), ("butter", 30, "g")],
    (320, 9, 46, 11), ["Whisk flour, milk, eggs and sugar into a batter.", "Fry ladlefuls in buttered pan 2 min per side."])
add("Lentil Soup", 4, [VG, DF, GF], [("lentils", 250, "g"), ("onion", 1, ""), ("carrot", 2, ""), ("garlic", 2, ""), ("tomato", 2, ""), ("olive oil", 1, "tbsp"), ("salt", 1, "tsp")],
    (290, 17, 46, 4), ["Soften onion, carrot and garlic in oil.", "Add lentils, tomatoes and 1.2 L water.", "Simmer 25 min, season."])
add("Chicken Curry", 4, [DF, GF], [("chicken breast", 500, "g"), ("onion", 2, ""), ("tomato", 3, ""), ("garlic", 3, ""), ("curry powder", 2, "tbsp"), ("coconut milk", 400, "ml"), ("rice", 300, "g")],
    (560, 38, 58, 20), ["Brown the chicken, remove.", "Fry onion, garlic and curry powder.", "Add tomatoes and coconut milk, return chicken, simmer 20 min.", "Serve with rice."])
add("Greek Salad", 2, [V, GF], [("cucumber", 1, ""), ("tomato", 3, ""), ("feta", 100, "g"), ("olive oil", 2, "tbsp"), ("onion", 1, ""), ("olives", 50, "g")],
    (310, 9, 11, 26), ["Chop vegetables.", "Add feta and olives, dress with olive oil."])
add("Bean Burrito", 2, [V, DF], [("tortilla", 4, ""), ("black beans", 300, "g"), ("rice", 150, "g"), ("bell pepper", 1, ""), ("onion", 1, ""), ("salsa", 4, "tbsp")],
    (560, 20, 98, 9), ["Cook rice.", "Fry onion, pepper and beans.", "Fill tortillas with rice, beans and salsa; roll up."])
add("Spaghetti Bolognese", 4, [DF], [("spaghetti", 400, "g"), ("minced beef", 400, "g"), ("onion", 1, ""), ("garlic", 3, ""), ("tomato", 6, ""), ("carrot", 1, ""), ("olive oil", 1, "tbsp")],
    (610, 36, 78, 16), ["Brown the beef with onion, carrot and garlic.", "Add chopped tomatoes, simmer 30 min.", "Serve over cooked spaghetti."])
add("Mushroom Risotto", 3, [V, GF], [("rice", 250, "g"), ("mushroom", 250, "g"), ("onion", 1, ""), ("butter", 30, "g"), ("parmesan", 40, "g"), ("vegetable stock", 800, "ml")],
    (480, 14, 70, 14), ["Soften onion in butter, add rice.", "Add hot stock a ladle at a time, stirring, ~20 min.", "Fold in fried mushrooms and parmesan."])
add("Baked Salmon with Potatoes", 2, [GF, DF], [("salmon", 300, "g"), ("potato", 400, "g"), ("lemon", 1, ""), ("olive oil", 1, "tbsp"), ("salt", 1, "tsp"), ("broccoli", 150, "g")],
    (540, 38, 40, 24), ["Roast potato chunks 20 min at 200C.", "Add salmon and broccoli, roast 12 min.", "Finish with lemon."])
add("Tuna Sandwich", 2, [DF], [("tuna", 160, "g"), ("bread", 4, ""), ("mayonnaise", 2, "tbsp"), ("cucumber", 1, "")],
    (360, 26, 34, 12), ["Mix tuna with mayonnaise.", "Layer on bread with sliced cucumber."])
add("Banana Oat Porridge", 1, [V], [("oats", 60, "g"), ("milk", 250, "ml"), ("banana", 1, ""), ("honey", 1, "tbsp")],
    (380, 13, 68, 7), ["Simmer oats in milk 5 min.", "Top with sliced banana and honey."])
add("Veggie Omelette", 1, [V, GF], [("egg", 3, ""), ("bell pepper", 1, ""), ("onion", 1, ""), ("spinach", 30, "g"), ("butter", 10, "g")],
    (350, 22, 8, 25), ["Soften chopped vegetables in butter.", "Add beaten eggs, cook until set, fold."])
add("Chickpea Curry", 3, [VG, DF, GF], [("chickpeas", 400, "g"), ("onion", 1, ""), ("tomato", 3, ""), ("garlic", 2, ""), ("curry powder", 2, "tbsp"), ("coconut milk", 200, "ml"), ("rice", 200, "g")],
    (520, 16, 78, 16), ["Fry onion, garlic and curry powder.", "Add tomatoes, chickpeas and coconut milk; simmer 15 min.", "Serve with rice."])
add("Caprese Sandwich", 2, [V], [("bread", 4, ""), ("mozzarella", 125, "g"), ("tomato", 2, ""), ("basil", 10, "g"), ("olive oil", 1, "tbsp")],
    (400, 18, 38, 18), ["Slice tomato and mozzarella.", "Layer with basil on bread and drizzle with oil."])
add("Beef Tacos", 3, [DF], [("tortilla", 6, ""), ("minced beef", 300, "g"), ("onion", 1, ""), ("tomato", 2, ""), ("cheese", 60, "g"), ("salsa", 3, "tbsp")],
    (500, 28, 42, 24), ["Brown beef with onion.", "Fill tortillas with beef, tomato, cheese and salsa."])
add("Potato Leek Soup", 4, [V, GF], [("potato", 600, "g"), ("leek", 2, ""), ("butter", 30, "g"), ("vegetable stock", 900, "ml"), ("milk", 100, "ml")],
    (240, 6, 34, 9), ["Soften leeks in butter.", "Add potatoes and stock, simmer 20 min.", "Blend, stir in milk."])
add("Egg Fried Rice", 2, [V, DF], [("rice", 250, "g"), ("egg", 3, ""), ("peas", 80, "g"), ("carrot", 1, ""), ("soy sauce", 2, "tbsp"), ("spring onion", 2, "")],
    (460, 17, 70, 12), ["Stir-fry carrot and peas.", "Scramble in the eggs.", "Add cold cooked rice and soy sauce."])
add("Roast Chicken and Veg", 4, [DF, GF], [("chicken thigh", 800, "g"), ("potato", 600, "g"), ("carrot", 3, ""), ("onion", 2, ""), ("olive oil", 2, "tbsp"), ("salt", 1, "tsp")],
    (580, 42, 36, 28), ["Toss everything in oil and salt.", "Roast at 200C for 45 min."])
add("Yoghurt Parfait", 1, [V, GF], [("yoghurt", 200, "g"), ("oats", 30, "g"), ("banana", 1, ""), ("honey", 1, "tbsp")],
    (330, 14, 56, 6), ["Layer yoghurt, oats and sliced banana.", "Drizzle with honey."])
add("Shakshuka", 2, [V, DF, GF], [("egg", 4, ""), ("tomato", 5, ""), ("bell pepper", 1, ""), ("onion", 1, ""), ("garlic", 2, ""), ("olive oil", 1, "tbsp")],
    (330, 18, 20, 20), ["Fry onion, pepper and garlic.", "Add tomatoes, simmer 10 min.", "Make wells, crack in eggs, cover until set."])
add("Mac and Cheese", 3, [V], [("pasta", 300, "g"), ("cheese", 200, "g"), ("milk", 400, "ml"), ("butter", 30, "g"), ("flour", 30, "g")],
    (640, 27, 72, 26), ["Cook pasta.", "Make a roux with butter and flour, whisk in milk, melt in cheese.", "Combine."])
add("Garlic Butter Prawns", 2, [GF], [("prawns", 300, "g"), ("garlic", 4, ""), ("butter", 40, "g"), ("lemon", 1, ""), ("parsley", 10, "g")],
    (310, 30, 4, 20), ["Melt butter, fry garlic 1 min.", "Add prawns 3 min.", "Finish with lemon and parsley."])
add("Spinach and Feta Pasta", 3, [V], [("pasta", 300, "g"), ("spinach", 150, "g"), ("feta", 100, "g"), ("garlic", 2, ""), ("olive oil", 2, "tbsp")],
    (470, 17, 68, 14), ["Cook pasta.", "Wilt spinach with garlic in oil.", "Toss with pasta and crumbled feta."])
add("Sweet Potato Black Bean Bowl", 2, [VG, DF, GF], [("sweet potato", 400, "g"), ("black beans", 200, "g"), ("rice", 150, "g"), ("avocado", 1, ""), ("lime", 1, "")],
    (590, 17, 98, 15), ["Roast cubed sweet potato 25 min.", "Serve over rice with beans and sliced avocado, squeeze of lime."])
add("French Toast", 2, [V], [("bread", 4, ""), ("egg", 2, ""), ("milk", 100, "ml"), ("butter", 20, "g"), ("sugar", 1, "tbsp")],
    (390, 15, 40, 18), ["Whisk eggs, milk and sugar.", "Soak bread, fry in butter until golden."])
add("Cucumber Yoghurt Dip with Pitta", 2, [V], [("yoghurt", 200, "g"), ("cucumber", 1, ""), ("garlic", 1, ""), ("pitta", 4, "")],
    (260, 12, 38, 6), ["Grate cucumber, mix with yoghurt and garlic.", "Serve with warm pitta."])
add("Beef Stir Fry", 2, [DF], [("beef steak", 250, "g"), ("broccoli", 150, "g"), ("bell pepper", 1, ""), ("soy sauce", 2, "tbsp"), ("garlic", 2, ""), ("rice", 200, "g")],
    (570, 38, 62, 16), ["Slice beef thinly, sear on high heat.", "Add vegetables and garlic, then soy sauce.", "Serve with rice."])
add("Tomato Soup", 3, [VG, DF, GF], [("tomato", 8, ""), ("onion", 1, ""), ("garlic", 2, ""), ("vegetable stock", 500, "ml"), ("olive oil", 1, "tbsp")],
    (140, 4, 20, 5), ["Soften onion and garlic in oil.", "Add tomatoes and stock, simmer 20 min, blend."])
add("Apple Cinnamon Oats", 1, [VG, DF], [("oats", 60, "g"), ("apple", 1, ""), ("cinnamon", 1, "tsp"), ("water", 250, "ml")],
    (270, 7, 52, 5), ["Simmer oats in water 5 min.", "Top with diced apple and cinnamon."])
