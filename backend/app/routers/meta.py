from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app import models, schemas, parser
from app.dependencies import get_db

router = APIRouter(
    tags=["meta"],
)


@router.get("/synonyms", response_model=list[schemas.Synonym])
def get_synonyms(db: Session = Depends(get_db)):
    return db.query(models.Synonym).order_by(models.Synonym.alias.asc()).all()

@router.post("/synonyms", response_model=schemas.Synonym)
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

@router.delete("/synonyms/{alias}")
def remove_synonym(alias: str, db: Session = Depends(get_db)):
    a = alias.strip().lower()
    s = db.query(models.Synonym).filter(models.Synonym.alias == a).first()
    if s:
        db.delete(s)
        db.commit()
    return {"message": "Removed"}

@router.get("/books")
def list_books(db: Session = Depends(get_db)):
    rows = db.query(models.Recipe.source_book).filter(models.Recipe.source_book.isnot(None)).all()
    # rows is list of tuples (source_book,)
    books = sorted({(r[0] or "").strip() for r in rows if (r[0] or "").strip()})
    return {"books": books}

@router.post("/seed")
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
