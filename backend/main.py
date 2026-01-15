from fastapi import FastAPI, Depends, HTTPException, Query, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import Any, List, Optional
import requests
import shutil
import os

from app import models, schemas, database, parser
import re
from math import isfinite
import sqlite3

# Create tables (including new CartItem)
models.Base.metadata.create_all(bind=database.engine)

app = FastAPI()

# Ensure cart_items.scale column exists (INTEGER default 10 for 1.0x)
def ensure_cart_scale_column():
    try:
        conn = sqlite3.connect("./recipes.db")
        cur = conn.cursor()
        cur.execute("PRAGMA table_info(cart_items)")
        cols = [row[1] for row in cur.fetchall()]
        if "scale" not in cols:
            cur.execute("ALTER TABLE cart_items ADD COLUMN scale INTEGER DEFAULT 10")
            conn.commit()
    except Exception as e:
        print("Failed to ensure scale column:", e)
    finally:
        try:
            conn.close()
        except:
            pass

ensure_cart_scale_column()

# Ensure recipes.notes column exists
def ensure_recipe_notes_column():
    try:
        conn = sqlite3.connect("./recipes.db")
        cur = conn.cursor()
        cur.execute("PRAGMA table_info(recipes)")
        cols = [row[1] for row in cur.fetchall()]
        if "notes" not in cols:
            cur.execute("ALTER TABLE recipes ADD COLUMN notes TEXT")
            conn.commit()
    except Exception as e:
        print("Failed to ensure notes column:", e)
    finally:
        try:
            conn.close()
        except:
            pass

ensure_recipe_notes_column()

# Ensure larder columns exist
def ensure_larder_columns():
    try:
        conn = sqlite3.connect("./recipes.db")
        cur = conn.cursor()
        cur.execute("PRAGMA table_info(larder_items)")
        cols = [row[1] for row in cur.fetchall()]
        if "qty" not in cols:
            cur.execute("ALTER TABLE larder_items ADD COLUMN qty INTEGER DEFAULT 0")
        if "unit" not in cols:
            cur.execute("ALTER TABLE larder_items ADD COLUMN unit TEXT")
        conn.commit()
    except Exception as e:
        print("Failed to ensure larder columns:", e)
    finally:
        try:
            conn.close()
        except:
            pass

ensure_larder_columns()
def ensure_default_larder_items():
    try:
        db = database.SessionLocal()
        defaults = ["salt", "pepper", "evoo", "oil"]
        for name in defaults:
            n = (name or "").strip().lower()
            if not n:
                continue
            existing = db.query(models.LarderItem).filter(models.LarderItem.name == n).first()
            if not existing:
                li = models.LarderItem(name=n)
                db.add(li)
        db.commit()
    except Exception as e:
        print("Failed to ensure default larder items:", e)
    finally:
        try:
            db.close()
        except:
            pass
ensure_default_larder_items()
# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

origins = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://localhost:5174",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def read_root():
    return {"message": "Recipe App API"}

@app.post("/seed")
def seed_db(db: Session = Depends(get_db)):
    try:
        recipes_data = parser.parse_recipes("data/recipes.txt")
        count = 0
        for r_data in recipes_data:
            existing = db.query(models.Recipe).filter(models.Recipe.title == r_data["title"]).first()
            if not existing:
                db_recipe = models.Recipe(
                    title=r_data["title"],
                    rating=r_data["rating"],
                    instructions="",
                    source_url=r_data.get("source_url"),
                    source_book=r_data.get("source_book"),
                    source_page=r_data.get("source_page")
                )
                db.add(db_recipe)
                db.commit()
                db.refresh(db_recipe)
                
                for ing in r_data["ingredients"]:
                    db_ing = models.Ingredient(name=ing, recipe_id=db_recipe.id)
                    db.add(db_ing)
                
                count += 1
        db.commit()
        return {"message": f"Seeded {count} new recipes"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/recipes", response_model=List[schemas.Recipe])
def read_recipes(
    skip: int = 0, 
    limit: int = 100, 
    min_rating: Optional[int] = Query(None),
    ingredient: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    sort_by: Optional[str] = None,
    tags: Optional[List[str]] = Query(None),
    excluded_tags: Optional[List[str]] = Query(None),
    source_type: Optional[str] = Query(None, description="web, book, or other"),
    source_name: Optional[str] = Query(None, description="specific book or website name"),
    unrated: Optional[str] = Query(None, description="include or exclude unrated recipes"),
    has_photo: Optional[str] = Query(None, description="include or exclude recipes with a photo"),
    has_url: Optional[str] = Query(None, description="include or exclude recipes with a URL"),
    has_book: Optional[str] = Query(None, description="include or exclude recipes with book info"),
    db: Session = Depends(get_db)
):
    query = db.query(models.Recipe)
    
    if min_rating:
        query = query.filter(models.Recipe.rating >= min_rating)
        
    if ingredient:
        query = query.join(models.Ingredient).filter(models.Ingredient.name.ilike(f"%{ingredient}%"))
    
    if q:
        search = f"%{q}%"
        query = query.filter(
            or_(
                models.Recipe.title.ilike(search),
                models.Recipe.ingredients.any(models.Ingredient.name.ilike(search)),
                models.Recipe.tags.any(models.Tag.name.ilike(search)),
                models.Recipe.source_book.ilike(search),
                models.Recipe.source_url.ilike(search),
                models.Recipe.notes.ilike(search)
            )
        )
    
    if tags:
        for tag in tags:
            # Filter recipes that have this tag
            query = query.filter(models.Recipe.tags.any(models.Tag.name == tag))

    if excluded_tags:
        for tag in excluded_tags:
            # Filter recipes that DO NOT have this tag
            query = query.filter(~models.Recipe.tags.any(models.Tag.name == tag))
    
    if source_type:
        if source_type == "web":
            query = query.filter(models.Recipe.source_url.isnot(None))
        elif source_type == "book":
            query = query.filter(models.Recipe.source_book.isnot(None))
    
    if source_name:
        # Simple ilike search across source fields
        query = query.filter(
            or_(
                models.Recipe.source_book.ilike(f"%{source_name}%"),
                models.Recipe.source_url.ilike(f"%{source_name}%")
            )
        )
    
    if unrated == "include":
        query = query.filter(models.Recipe.rating.is_(None))
    elif unrated == "exclude":
        query = query.filter(models.Recipe.rating.is_not(None))
    
    if has_photo == "include":
        query = query.filter(models.Recipe.image_url.isnot(None))
    elif has_photo == "exclude":
        query = query.filter(models.Recipe.image_url.is_(None))
    
    if has_url == "include":
        query = query.filter(models.Recipe.source_url.isnot(None))
    elif has_url == "exclude":
        query = query.filter(models.Recipe.source_url.is_(None))
    
    if has_book == "include":
        query = query.filter(models.Recipe.source_book.isnot(None))
    elif has_book == "exclude":
        query = query.filter(models.Recipe.source_book.is_(None))

    if sort_by == "rating_desc":
        query = query.order_by(models.Recipe.rating.desc())
    elif sort_by == "rating_asc":
        query = query.order_by(models.Recipe.rating.asc())
    elif sort_by == "title":
        query = query.order_by(models.Recipe.title.asc())
        
    recipes = query.offset(skip).limit(limit).all()
    return recipes

@app.post("/recipes", response_model=schemas.Recipe)
def create_recipe(recipe: schemas.RecipeCreate, db: Session = Depends(get_db)):
    db_recipe = models.Recipe(
        title=recipe.title, 
        rating=recipe.rating, 
        instructions=recipe.instructions, 
        image_url=recipe.image_url,
        notes=recipe.notes,
        source_url=recipe.source_url,
        source_book=recipe.source_book,
        source_page=recipe.source_page
    )
    db.add(db_recipe)
    db.commit()
    db.refresh(db_recipe)
    
    for ing in recipe.ingredients:
        db_ing = models.Ingredient(name=ing, recipe_id=db_recipe.id)
        db.add(db_ing)

    if recipe.tags:
        for tag_name in recipe.tags:
            tag_name = tag_name.strip()
            if not tag_name: continue
            
            # Find or create tag
            db_tag = db.query(models.Tag).filter(models.Tag.name == tag_name).first()
            if not db_tag:
                db_tag = models.Tag(name=tag_name)
                db.add(db_tag)
                db.commit()
                db.refresh(db_tag)
            
            # Associate tag with recipe
            db_recipe.tags.append(db_tag)
        
    db.commit()
    db.refresh(db_recipe)
    return db_recipe

@app.get("/tags", response_model=List[schemas.Tag])
def read_tags(db: Session = Depends(get_db)):
    return db.query(models.Tag).filter(models.Tag.recipes.any()).all()

@app.post("/recipes/{recipe_id}/tags")
def add_tag_to_recipe(recipe_id: int, tag: schemas.TagCreate, db: Session = Depends(get_db)):
    recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
        
    tag_name = tag.name.strip()
    db_tag = db.query(models.Tag).filter(models.Tag.name == tag_name).first()
    if not db_tag:
        db_tag = models.Tag(name=tag_name)
        db.add(db_tag)
        db.commit()
        db.refresh(db_tag)
        
    if db_tag not in recipe.tags:
        recipe.tags.append(db_tag)
        db.commit()
        
    return {"message": "Tag added", "tag": {"id": db_tag.id, "name": db_tag.name}}

@app.delete("/recipes/{recipe_id}/tags/{tag_name}")
def remove_tag_from_recipe(recipe_id: int, tag_name: str, db: Session = Depends(get_db)):
    recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
        
    tag = db.query(models.Tag).filter(models.Tag.name == tag_name).first()
    if tag and tag in recipe.tags:
        recipe.tags.remove(tag)
        db.commit()
        
    return {"message": "Tag removed"}

@app.post("/upload-image/{recipe_id}")
async def upload_image(recipe_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    # Ensure static directory exists
    os.makedirs("static/images", exist_ok=True)
    
    # Save file
    file_extension = os.path.splitext(file.filename)[1]
    file_name = f"recipe_{recipe_id}{file_extension}"
    file_path = f"static/images/{file_name}"
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Update recipe image_url
    # URL should be relative to server root, e.g. /static/images/...
    image_url = f"/static/images/{file_name}"
    recipe.image_url = image_url
    db.commit()
    
    return {"image_url": image_url}

# Cart Endpoints

@app.get("/cart", response_model=List[schemas.CartItem])
def get_cart(db: Session = Depends(get_db)):
    items = db.query(models.CartItem).all()
    out = []
    for i in items:
        out.append({
            "id": i.id,
            "recipe_id": i.recipe_id,
            "scale": (i.scale or 10) / 10.0,
            "recipe": i.recipe
        })
    return out

@app.post("/cart", response_model=schemas.CartItem)
def add_to_cart(item: schemas.CartItemCreate, db: Session = Depends(get_db)):
    # Check if recipe exists
    recipe = db.query(models.Recipe).filter(models.Recipe.id == item.recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    # scale provided as float (one decimal allowed). Store as integer tenths.
    tenths = 10
    if item.scale is not None:
        try:
            tenths = int(round(float(item.scale) * 10))
            tenths = max(1, min(100, tenths))  # clamp between 0.1x and 10.0x
        except:
            tenths = 10
    cart_item = models.CartItem(recipe_id=item.recipe_id, scale=tenths)
    db.add(cart_item)
    db.commit()
    db.refresh(cart_item)
    return {
        "id": cart_item.id,
        "recipe_id": cart_item.recipe_id,
        "scale": (cart_item.scale or 10) / 10.0,
        "recipe": cart_item.recipe
    }

@app.delete("/cart/{item_id}")
def remove_from_cart(item_id: int, db: Session = Depends(get_db)):
    item = db.query(models.CartItem).filter(models.CartItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    db.delete(item)
    db.commit()
    return {"message": "Item removed"}

@app.put("/cart/{item_id}/scale", response_model=schemas.CartItem)
def update_cart_item_scale(item_id: int, payload: dict, db: Session = Depends(get_db)):
    item = db.query(models.CartItem).filter(models.CartItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    scale = payload.get("scale")
    if scale is None:
        raise HTTPException(status_code=400, detail="Missing scale")
    try:
        tenths = int(round(float(scale) * 10))
    except:
        raise HTTPException(status_code=400, detail="Invalid scale")
    tenths = max(1, min(100, tenths))
    item.scale = tenths
    db.commit()
    db.refresh(item)
    return {
        "id": item.id,
        "recipe_id": item.recipe_id,
        "scale": (item.scale or 10) / 10.0,
        "recipe": item.recipe
    }

@app.delete("/cart")
def clear_cart(db: Session = Depends(get_db)):
    db.query(models.CartItem).delete()
    db.commit()
    return {"message": "Cart cleared"}

@app.get("/shopping-list")
def generate_shopping_list(db: Session = Depends(get_db)):
    cart_items = db.query(models.CartItem).all()
    unit_alias = {
        "tsp": "tsp", "tsps": "tsp", "teaspoon": "tsp", "teaspoons": "tsp",
        "tbsp": "tbsp", "tbsps": "tbsp", "tablespoon": "tbsp", "tablespoons": "tbsp",
        "cup": "cup", "cups": "cup",
        "oz": "oz", "ounce": "oz", "ounces": "oz",
        "lb": "lb", "lbs": "lb", "pound": "lb", "pounds": "lb",
        "g": "g", "gram": "g", "grams": "g",
        "kg": "kg", "kilogram": "kg", "kilograms": "kg",
        "clove": "clove", "cloves": "clove",
        "can": "can", "cans": "can",
        "inch": "\"", "inches": "\"", "\"": "\"",
    }
    vol_to_tsp = {"tsp": 1.0, "tbsp": 3.0, "cup": 48.0}
    mass_to_oz = {"oz": 1.0, "lb": 16.0}
    mass_to_g = {"g": 1.0, "kg": 1000.0}
    def singularize(s: str) -> str:
        s = s.strip().lower()
        if s.endswith("ies"):
            return s[:-3] + "y"
        if s.endswith("sses") or s.endswith("us") or s.endswith("ss"):
            return s
        if s.endswith("s"):
            return s[:-1]
        return s
    def clean_item(s: str) -> str:
        s = s.strip().lower()
        s = re.sub(r"[,\(\)]", " ", s)
        s = re.sub(r"\bof\b", " ", s)
        s = re.sub(r"\bsmall\b|\bmedium\b|\blarge\b|\bfresh\b|\bdried\b|\bchopped\b|\bminced\b|\bsliced\b|\bto taste\b", " ", s)
        s = re.sub(r"\s+", " ", s).strip()
        return singularize(s)
    def parse_qty_token(s: str) -> float:
        s = s.strip()
        if re.match(r"^\d+\s+\d+/\d+$", s):
            parts = s.split()
            return float(parts[0]) + eval(parts[1].replace(" ", ""))
        if re.match(r"^\d+/\d+$", s):
            num, den = s.split("/")
            return float(num) / float(den)
        if re.match(r"^\d+(?:\.\d+)?$", s):
            return float(s)
        if s in {"a", "an"}:
            return 1.0
        if s == "half":
            return 0.5
        return float("nan")
    def parse_line(line: str):
        t = line.strip()
        t = t.replace("½", "1/2").replace("¼", "1/4").replace("¾", "3/4").replace("”", " inch").replace("″", " inch")
        qty = float("nan")
        unit = None
        rest = t
        m = re.match(r"^(\d+(?:\s\d+/\d+|/\d+|\.\d+)?)(?:\s*(?:to|-|–)\s*\d+(?:\s\d+/\d+|/\d+|\.\d+)?)?\s*(\w+)?\s*(.*)$", t)
        if m:
            qty = parse_qty_token(m.group(1))
            u = m.group(2)
            rest = m.group(3) or ""
            if u:
                u_l = u.lower()
                u_norm = unit_alias.get(u_l)
                if u_norm:
                    unit = u_norm
                else:
                    rest = (u + " " + rest).strip()
                    unit = None
        else:
            m2 = re.match(r"^(a|an|half)\s+(\w+)?\s*(.*)$", t.lower())
            if m2:
                qty = parse_qty_token(m2.group(1))
                u = m2.group(2)
                rest = m2.group(3) or ""
                if u:
                    u_l = u.lower()
                    u_norm = unit_alias.get(u_l)
                    if u_norm:
                        unit = u_norm
                    else:
                        rest = (u + " " + rest).strip()
                        unit = None
        if not unit:
            for u_word in ["clove", "cloves", "can", "cans", "inch", "inches"]:
                if re.search(rf"\b{u_word}\b", rest.lower()):
                    unit = unit_alias[u_word]
                    rest = re.sub(rf"\b{u_word}\b", " ", rest, flags=re.IGNORECASE).strip()
                    break
        item = clean_item(rest) if rest else clean_item(t)
        if unit == "clove" and "garlic" in item:
            item = "garlic"
        if item.endswith("lemon"):
            item = "lemon"
        return item, qty, unit
    def remove_number_prefix(s: str) -> str:
        return re.sub(r"^\d+\.\s+", "", s)
    agg = {}
    notes = {}
    # BEGIN: My simple implementation without all the garbage
    out = []
    for ci in cart_items:
        recipe = ci.recipe
        scale: int = int((ci.scale or 10.0) / 10.0)
        print(scale)
        for ingredient in recipe.ingredients:
            for _ in range(scale):
                out.append(ingredient.name)
    out = sorted(out, key=remove_number_prefix)
    return {"shopping_list": out}
    # END: My simple implementation without all the garbage
    for ci in cart_items:
        for ing in ci.recipe.ingredients:
            item, qty, unit = parse_line(ing.name)
            if item and isfinite(qty) and unit:
                key_unit = unit
                if unit in vol_to_tsp:
                    key_unit = "tsp"
                    qty = qty * vol_to_tsp[unit]
                elif unit in mass_to_oz:
                    key_unit = "oz"
                    qty = qty * mass_to_oz[unit]
                elif unit in mass_to_g:
                    key_unit = "g"
                    qty = qty * mass_to_g[unit]
                scale = (ci.scale or 10) / 10.0
                key = (item, key_unit)
                agg[key] = agg.get(key, 0.0) + qty * scale
            else:
                scale = (ci.scale or 10) / 10.0
                notes[item] = notes.get(item, 0.0) + scale
    out = []
    def fmt_num(v: float):
        v = round(v, 1)
        return str(int(round(v))) if abs(v - round(v)) < 1e-9 else f"{v:.1f}"
    for (item, unit), qty in sorted(agg.items()):
        if unit == "tsp":
            if qty >= 48:
                v = qty / 48.0
                out.append(f"{item}: {fmt_num(v)} cup")
            elif qty >= 3:
                v = qty / 3.0
                out.append(f"{item}: {fmt_num(v)} tbsp")
            else:
                out.append(f"{item}: {fmt_num(qty)} tsp")
        elif unit == "oz":
            if qty >= 16:
                v = qty / 16.0
                out.append(f"{item}: {fmt_num(v)} lb")
            else:
                out.append(f"{item}: {fmt_num(qty)} oz")
        elif unit == "g":
            if qty >= 1000:
                v = qty / 1000.0
                out.append(f"{item}: {fmt_num(v)} kg")
            else:
                out.append(f"{item}: {fmt_num(qty)} g")
        else:
            out.append(f"{item}: {fmt_num(qty)} {unit}")
    for item, count in sorted(notes.items()):
        if abs(count - round(count)) < 1e-9:
            c = int(round(count))
            out.append(item if c == 1 else f"{item} ×{c}")
        else:
            out.append(f"{item} ×{count:.1f}")
    return {"shopping_list": out}

@app.put("/recipes/{recipe_id}", response_model=schemas.Recipe)
def update_recipe(recipe_id: int, recipe_update: schemas.RecipeUpdate, db: Session = Depends(get_db)):
    db_recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if not db_recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    if recipe_update.delete_image:
        db_recipe.image_url = None
    if recipe_update.title is not None:
        db_recipe.title = recipe_update.title
    if recipe_update.rating is not None:
        db_recipe.rating = recipe_update.rating
    if recipe_update.instructions is not None:
        db_recipe.instructions = recipe_update.instructions
    if recipe_update.image_url is not None:
        db_recipe.image_url = recipe_update.image_url
    if recipe_update.notes is not None:
        db_recipe.notes = recipe_update.notes
    if recipe_update.source_url is not None:
        db_recipe.source_url = recipe_update.source_url
    if recipe_update.source_book is not None:
        db_recipe.source_book = recipe_update.source_book
    if recipe_update.source_page is not None:
        db_recipe.source_page = recipe_update.source_page
    
    if recipe_update.ingredients is not None:
        db.query(models.Ingredient).filter(models.Ingredient.recipe_id == recipe_id).delete()
        for ing in recipe_update.ingredients:
            if ing.strip():
                db.add(models.Ingredient(name=ing.strip(), recipe_id=recipe_id))
    
    db.commit()
    db.refresh(db_recipe)
    return db_recipe

@app.post("/download-image/{recipe_id}")
def download_image(recipe_id: int, payload: dict, db: Session = Depends(get_db)):
    recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    url = payload.get("url")
    if not url:
        raise HTTPException(status_code=400, detail="Missing url")
    os.makedirs("static/images", exist_ok=True)
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "image/*,*/*;q=0.8",
        "Referer": url
    }
    try:
        resp = requests.get(url, headers=headers, timeout=10, stream=True)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch image: {e}")
    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail="Failed to fetch image")
    content_type = resp.headers.get("Content-Type", "")
    ext = ".jpg"
    if "png" in content_type:
        ext = ".png"
    elif "jpeg" in content_type or "jpg" in content_type:
        ext = ".jpg"
    elif "webp" in content_type:
        ext = ".webp"
    file_name = f"recipe_{recipe_id}_{int(os.path.getmtime(__file__))}{ext}"
    file_path = f"static/images/{file_name}"
    with open(file_path, "wb") as f:
        for chunk in resp.iter_content(8192):
            if chunk:
                f.write(chunk)
    image_url = f"/static/images/{file_name}"
    recipe.image_url = image_url
    db.commit()
    return {"image_url": image_url}

@app.delete("/recipes/{recipe_id}")
def delete_recipe(recipe_id: int, db: Session = Depends(get_db)):
    recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    recipe.tags = []
    db.commit()
    db.delete(recipe)
    db.commit()
    return {"message": "Recipe deleted"}

# Larder Endpoints and Suggestions

@app.get("/larder", response_model=List[schemas.LarderItem])
def get_larder(db: Session = Depends(get_db)):
    return db.query(models.LarderItem).order_by(models.LarderItem.name.asc()).all()

@app.post("/larder", response_model=schemas.LarderItem)
def add_larder_item(item: schemas.LarderItemCreate, db: Session = Depends(get_db)):
    name = item.name.strip().lower()
    if not name:
        raise HTTPException(status_code=400, detail="Invalid name")
    existing = db.query(models.LarderItem).filter(models.LarderItem.name == name).first()
    if existing:
        # update qty/unit if provided
        if item.qty is not None:
            try:
                tenths = int(round(float(item.qty) * 10))
                tenths = max(0, min(100000, tenths))
                existing.qty = tenths
            except:
                pass
        if item.unit is not None:
            existing.unit = (item.unit or "").strip().lower()
        db.commit()
        db.refresh(existing)
        return existing
    li = models.LarderItem(name=name)
    if item.qty is not None:
        try:
            tenths = int(round(float(item.qty) * 10))
            tenths = max(0, min(100000, tenths))
            li.qty = tenths
        except:
            li.qty = 0
    if item.unit is not None:
        li.unit = (item.unit or "").strip().lower()
    db.add(li)
    db.commit()
    db.refresh(li)
    return li

@app.delete("/larder/{name}")
def remove_larder_item(name: str, db: Session = Depends(get_db)):
    n = name.strip().lower()
    item = db.query(models.LarderItem).filter(models.LarderItem.name == n).first()
    if item:
        db.delete(item)
        db.commit()
    return {"message": "Removed"}

@app.get("/suggested-recipes")
def suggested_recipes(db: Session = Depends(get_db)):
    larder_items = db.query(models.LarderItem).all()
    synonyms = {s.alias.strip().lower(): s.canonical.strip().lower() for s in db.query(models.Synonym).all()}
    unit_alias = {
        "tsp": "tsp", "tsps": "tsp", "teaspoon": "tsp", "teaspoons": "tsp",
        "tbsp": "tbsp", "tbsps": "tbsp", "tablespoon": "tbsp", "tablespoons": "tbsp",
        "cup": "cup", "cups": "cup",
        "oz": "oz", "ounce": "oz", "ounces": "oz",
        "lb": "lb", "lbs": "lb", "pound": "lb", "pounds": "lb",
        "g": "g", "gram": "g", "grams": "g",
        "kg": "kg", "kilogram": "kg", "kilograms": "kg",
        "clove": "clove", "cloves": "clove",
        "can": "can", "cans": "can",
        "inch": "inch", "inches": "inch"
    }
    vol_to_tsp = {"tsp": 1.0, "tbsp": 3.0, "cup": 48.0}
    mass_to_oz = {"oz": 1.0, "lb": 16.0}
    mass_to_g = {"g": 1.0, "kg": 1000.0}
    def singularize_local(s: str) -> str:
        s = s.strip().lower()
        if s.endswith("ies"):
            return s[:-3] + "y"
        if s.endswith("sses") or s.endswith("us") or s.endswith("ss"):
            return s
        if s.endswith("s"):
            return s[:-1]
        return s
    def normalize_item(s: str) -> str:
        s = s.strip().lower()
        s = re.sub(r"[,\(\)]", " ", s)
        s = re.sub(r"\bof\b", " ", s)
        s = re.sub(r"\bsmall\b|\bmedium\b|\blarge\b|\bfresh\b|\bdried\b|\bchopped\b|\bminced\b|\bsliced\b|\bto taste\b", " ", s)
        s = re.sub(r"\s+", " ", s).strip()
        s = singularize_local(s)
        if s.endswith("lemon"):
            s = "lemon"
        if s in synonyms:
            s = synonyms[s]
        if "olive oil" in s or "evoo" in s:
            s = "olive oil"
        elif "pepper" in s:
            s = "pepper"
        elif "salt" in s:
            s = "salt"
        return s
    def parse_qty_token(s: str) -> float:
        s = s.strip()
        if re.match(r"^\d+\s+\d+/\d+$", s):
            parts = s.split()
            return float(parts[0]) + eval(parts[1].replace(" ", ""))
        if re.match(r"^\d+/\d+$", s):
            num, den = s.split("/")
            return float(num) / float(den)
        if re.match(r"^\d+(?:\.\d+)?$", s):
            return float(s)
        if s in {"a", "an"}:
            return 1.0
        if s == "half":
            return 0.5
        return float("nan")
    def parse_qty_unit(text: str):
        t = text.strip()
        t = t.replace("½", "1/2").replace("¼", "1/4").replace("¾", "3/4")
        qty = float("nan")
        unit = None
        rest = t
        m = re.match(r"^(\d+(?:\s\d+/\d+|/\d+|\.\d+)?)(?:\s*(?:to|-|–)\s*\d+(?:\s\d+/\d+|/\d+|\.\d+)?)?\s*(\w+)?\s*(.*)$", t)
        if m:
            qty = parse_qty_token(m.group(1))
            u = m.group(2)
            rest = m.group(3) or ""
            if u:
                u_norm = unit_alias.get(u.lower())
                if u_norm:
                    unit = u_norm
        item = normalize_item(rest) if rest else normalize_item(t)
        return item, qty, unit
    larder_set = set()
    for li in larder_items:
        name = normalize_item(li.name)
        if name:
            larder_set.add(name)
    staples = {"salt", "pepper", "olive oil", "oil", "evoo"}
    out = []
    for r in db.query(models.Recipe).all():
        if not r.ingredients:
            continue
        recipe_items = set()
        for ing in r.ingredients:
            item, qty, unit = parse_qty_unit(ing.name)
            name = item
            if not name:
                continue
            recipe_items.add(name)
        larder_non_implicit = set([n for n in larder_set if n not in staples])
        num_common = len(recipe_items & larder_non_implicit)
        missing_non_implicit = recipe_items - larder_non_implicit
        missing_set = recipe_items - larder_set
        out.append({
            "recipe_id": r.id,
            "title": r.title,
            "rating": r.rating or 0.0,
            "missing_non_implicit": len(missing_non_implicit),
            "missing_count": len(missing_set),
            "missing": list(missing_set),
            "common_count": num_common
        })
    out.sort(key=lambda x: (-x["common_count"], x["missing_non_implicit"], -x["rating"]))
    return {"suggestions": out}

# Synonyms management
@app.get("/synonyms", response_model=List[schemas.Synonym])
def get_synonyms(db: Session = Depends(get_db)):
    return db.query(models.Synonym).order_by(models.Synonym.alias.asc()).all()

@app.post("/synonyms", response_model=schemas.Synonym)
def add_synonym(s: schemas.SynonymCreate, db: Session = Depends(get_db)):
    alias = s.alias.strip().lower()
    canonical = s.canonical.strip().lower()
    if not alias or not canonical:
        raise HTTPException(status_code=400, detail="Invalid alias/canonical")
    existing = db.query(models.Synonym).filter(models.Synonym.alias == alias).first()
    if existing:
        existing.canonical = canonical
        db.commit()
        db.refresh(existing)
        return existing
    sm = models.Synonym(alias=alias, canonical=canonical)
    db.add(sm)
    db.commit()
    db.refresh(sm)
    return sm

@app.delete("/synonyms/{alias}")
def remove_synonym(alias: str, db: Session = Depends(get_db)):
    a = alias.strip().lower()
    s = db.query(models.Synonym).filter(models.Synonym.alias == a).first()
    if s:
        db.delete(s)
        db.commit()
    return {"message": "Removed"}

# Cooked meals
from datetime import datetime, timedelta

def week_bounds(dt: datetime):
    wd = dt.weekday()  # Monday=0
    start = datetime(dt.year, dt.month, dt.day) - timedelta(days=wd)
    end = start + timedelta(days=7)
    return start, end

@app.post("/cooked", response_model=schemas.CookedMeal)
def add_cooked(meal: schemas.CookedMealCreate, db: Session = Depends(get_db)):
    r = db.query(models.Recipe).filter(models.Recipe.id == meal.recipe_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Recipe not found")
    cm = models.CookedMeal(recipe_id=meal.recipe_id, cooked_at=datetime.utcnow())
    db.add(cm)
    db.commit()
    db.refresh(cm)
    return cm

@app.get("/cooked/week")
def get_cooked_week(db: Session = Depends(get_db)):
    now = datetime.utcnow()
    start, end = week_bounds(now)
    meals = db.query(models.CookedMeal).filter(models.CookedMeal.cooked_at >= start, models.CookedMeal.cooked_at < end).all()
    out = []
    for m in meals:
        r = db.query(models.Recipe).filter(models.Recipe.id == m.recipe_id).first()
        out.append({
            "id": m.id,
            "recipe_id": m.recipe_id,
            "title": r.title if r else "(deleted)",
            "cooked_at": m.cooked_at.isoformat(),
            "source_url": r.source_url if r else None,
            "source_book": r.source_book if r else None,
            "source_page": r.source_page if r else None
        })
    return {"meals": out}

@app.get("/cooked/summary")
def get_cooked_summary(db: Session = Depends(get_db)):
    meals = db.query(models.CookedMeal).all()
    counts = {}
    for m in meals:
        counts[m.recipe_id] = counts.get(m.recipe_id, 0) + 1
    out = []
    for rid, c in counts.items():
        r = db.query(models.Recipe).filter(models.Recipe.id == rid).first()
        out.append({
            "recipe_id": rid,
            "title": r.title if r else "(deleted)",
            "count": c,
            "source_url": r.source_url if r else None,
            "source_book": r.source_book if r else None,
            "source_page": r.source_page if r else None
        })
    out.sort(key=lambda x: (-x["count"], x["title"].lower()))
    return {"summary": out}

@app.get("/cooked/counts")
def get_cooked_counts(
    window: Optional[str] = Query("all", description="one of: week, month, 3m, 6m, year, all"),
    db: Session = Depends(get_db)
):
    now = datetime.utcnow()
    start = None
    w = (window or "all").lower()
    if w in ("week", "7d"):
        start = now - timedelta(days=7)
    elif w in ("month", "30d"):
        start = now - timedelta(days=30)
    elif w in ("3m", "90d"):
        start = now - timedelta(days=90)
    elif w in ("6m", "180d"):
        start = now - timedelta(days=180)
    elif w in ("year", "365d"):
        start = now - timedelta(days=365)
    elif w in ("all",):
        start = None
    counts = {}
    q = db.query(models.CookedMeal)
    if start is not None:
        q = q.filter(models.CookedMeal.cooked_at >= start)
    for m in q.all():
        counts[m.recipe_id] = counts.get(m.recipe_id, 0) + 1
    out = [{"recipe_id": rid, "count": c} for rid, c in counts.items()]
    return {"counts": out, "window": w}

@app.get("/recipes/duplicates")
def find_duplicate_recipes(
    min_title: float = Query(0.85, ge=0.0, le=1.0),
    min_ingredients: float = Query(0.6, ge=0.0, le=1.0),
    limit_pairs: int = Query(200, ge=1, le=5000),
    db: Session = Depends(get_db)
):
    recipes = db.query(models.Recipe).all()
    def normalize_text(s: str):
        s = (s or "").lower()
        s = re.sub(r"[^a-z0-9\s]", " ", s)
        s = re.sub(r"\s+", " ", s).strip()
        return s
    def tokens(s: str):
        return set([t for t in normalize_text(s).split(" ") if t])
    def jaccard(a: set, b: set):
        if not a and not b:
            return 1.0
        inter = len(a & b)
        union = len(a | b)
        return inter / union if union else 0.0
    def ing_tokens(recipe: models.Recipe):
        out = set()
        for ing in recipe.ingredients:
            n = normalize_text(ing.name)
            n = re.sub(r"\b\d+(\.\d+)?\b", " ", n)
            n = re.sub(r"\b(tsp|tsps|teaspoon|teaspoons|tbsp|tbsps|tablespoon|tablespoons|cup|cups|oz|ounce|ounces|lb|lbs|pound|pounds|g|gram|grams|kg|kilogram|kilograms|clove|cloves|can|cans|inch|inches)\b", " ", n)
            n = re.sub(r"\s+", " ", n).strip()
            for t in n.split(" "):
                if t:
                    out.add(t)
        return out
    pairs = []
    for i in range(len(recipes)):
        ri = recipes[i]
        ti = tokens(ri.title or "")
        ii = ing_tokens(ri)
        for j in range(i + 1, len(recipes)):
            rj = recipes[j]
            tj = tokens(rj.title or "")
            ij = ing_tokens(rj)
            ts = jaccard(ti, tj)
            iscore = jaccard(ii, ij)
            if ts >= min_title or iscore >= min_ingredients:
                shared_ing = list((ii & ij))[:10]
                pairs.append({
                    "a_id": ri.id,
                    "b_id": rj.id,
                    "a_title": ri.title,
                    "b_title": rj.title,
                    "title_score": round(ts, 3),
                    "ingredient_score": round(iscore, 3),
                    "shared": shared_ing
                })
                if len(pairs) >= limit_pairs:
                    break
        if len(pairs) >= limit_pairs:
            break
    pairs.sort(key=lambda p: (-max(p["title_score"], p["ingredient_score"]), p["a_title"].lower(), p["b_title"].lower()))
    return {"pairs": pairs}

@app.get("/books")
def list_books(db: Session = Depends(get_db)):
    rows = db.query(models.Recipe.source_book).filter(models.Recipe.source_book.isnot(None)).all()
    # rows is list of tuples (source_book,)
    books = sorted({(r[0] or "").strip() for r in rows if (r[0] or "").strip()})
    return {"books": books}
