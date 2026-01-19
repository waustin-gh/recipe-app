from fastapi.testclient import TestClient
from main import app

def test_read_main(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Recipe App API"}

def test_create_recipe(client):
    response = client.post(
        "/recipes",
        json={
            "title": "Test Recipe",
            "rating": 5,
            "instructions": "Mix everything.",
            "ingredients": ["1 cup flour", "2 eggs"],
            "tags": ["baking"]
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Test Recipe"
    assert data["rating"] == 5
    assert len(data["ingredients"]) == 2
    assert len(data["tags"]) == 1
    assert "id" in data

def test_get_recipes(client):
    # Create a recipe first
    client.post(
        "/recipes",
        json={
            "title": "Test Recipe 1",
            "ingredients": [],
            "rating": 4
        }
    )
    response = client.get("/recipes")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["title"] == "Test Recipe 1"

def test_cart_operations(client):
    # Create recipe
    r = client.post(
        "/recipes",
        json={"title": "Cart Recipe", "ingredients": ["1 apple"], "rating": 5}
    ).json()
    recipe_id = r["id"]

    # Add to cart
    res = client.post("/cart", json={"recipe_id": recipe_id, "scale": 1.5})
    assert res.status_code == 200
    cart_item = res.json()
    assert cart_item["recipe_id"] == recipe_id
    assert cart_item["scale"] == 1.5

    # Get cart
    res = client.get("/cart")
    assert res.status_code == 200
    assert len(res.json()) == 1

    # Update scale
    res = client.put(f"/cart/{cart_item['id']}/scale", json={"scale": 2.0})
    assert res.status_code == 200
    assert res.json()["scale"] == 2.0

    # Remove from cart
    res = client.delete(f"/cart/{cart_item['id']}")
    assert res.status_code == 200

    # Verify empty
    res = client.get("/cart")
    assert len(res.json()) == 0

def test_shopping_list(client):
    # Create recipe
    r = client.post(
        "/recipes",
        json={"title": "Pancakes", "ingredients": ["1 cup flour", "2 eggs", "1 tsp salt"], "rating": 5}
    ).json()
    
    # Add to cart with scale 2.0
    client.post("/cart", json={"recipe_id": r["id"], "scale": 2.0})

    # Get shopping list
    res = client.get("/shopping-list")
    assert res.status_code == 200
    data = res.json()
    sl = data["shopping_list"]
    
    # Expected: "2 cup flour", "4 egg", "2 tsp salt"
    # Order might vary so check presence
    assert len(sl) == 3
    assert "2 cup flour" in sl
    assert "4 egg" in sl
    assert "2 tsp salt" in sl

def test_shopping_list_aggregation(client):
    # This confirms that aggregation works correctly
    r = client.post(
        "/recipes",
        json={"title": "Cake", "ingredients": ["1 cup flour"], "rating": 5}
    ).json()
    client.post("/cart", json={"recipe_id": r["id"], "scale": 1.0})
    client.post("/cart", json={"recipe_id": r["id"], "scale": 1.0})
    
    res = client.get("/shopping-list")
    sl = res.json()["shopping_list"]
    
    # Expected: ["2 cup flour"]
    assert len(sl) == 1
    assert "2 cup flour" in sl


def test_shopping_list_synonyms(client):
    client.post("/synonyms", json={"alias": "scallions", "canonical": "green onions"})
    r1 = client.post(
        "/recipes",
        json={"title": "R1", "ingredients": ["1 cup scallions"], "rating": 5}
    ).json()
    r2 = client.post(
        "/recipes",
        json={"title": "R2", "ingredients": ["1 cup green onions"], "rating": 5}
    ).json()
    client.post("/cart", json={"recipe_id": r1["id"], "scale": 1.0})
    client.post("/cart", json={"recipe_id": r2["id"], "scale": 1.0})

    res = client.get("/shopping-list")
    sl = res.json()["shopping_list"]

    assert len(sl) == 1
    assert "2 cup green onion" in sl

def test_suggestions(client):
    # Add larder items
    client.post("/larder", json={"name": "flour"})
    client.post("/larder", json={"name": "sugar"})
    
    # Add recipes
    # Recipe 1: Flour, Sugar (Common: 2, Missing: 0)
    client.post("/recipes", json={"title": "Cookies", "ingredients": ["1 cup flour", "1 cup sugar"], "rating": 5})
    # Recipe 2: Flour, Eggs (Common: 1, Missing: 1)
    client.post("/recipes", json={"title": "Bread", "ingredients": ["1 cup flour", "2 eggs"], "rating": 4})
    
    res = client.get("/suggested-recipes")
    assert res.status_code == 200
    suggestions = res.json()["suggestions"]
    assert len(suggestions) == 2
    
    # Check order (sorted by common count desc)
    assert suggestions[0]["title"] == "Cookies"
    assert suggestions[0]["common_count"] == 2
    assert suggestions[1]["title"] == "Bread"
    assert suggestions[1]["common_count"] == 1


def test_larder_operations(client):
    # Add item
    res = client.post("/larder", json={"name": "Milk", "qty": 1.0, "unit": "liter"})
    assert res.status_code == 200
    assert res.json()["name"] == "milk"
    
    # Get larder
    res = client.get("/larder")
    assert res.status_code == 200
    
    names = [i["name"] for i in res.json()]
    assert "milk" in names

    # Delete item
    res = client.delete("/larder/milk")
    assert res.status_code == 200
    
    res = client.get("/larder")
    names = [i["name"] for i in res.json()]
    assert "milk" not in names
