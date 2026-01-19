from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.orm import Session

from app import models, schemas
from app.dependencies import get_db
from app.services.image_service import ImageService
from app.services.recipe_service import RecipeService
from typing import Optional

router = APIRouter(
    prefix="/recipes",
    tags=["recipes"],
)


@router.get("", response_model=list[schemas.Recipe])
def read_recipes(
    skip: int = 0,
    limit: int = 100,
    min_rating: Optional[int] = Query(None),
    ingredient: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    sort_by: Optional[str] = None,
    tags: Optional[list[str]] = Query(None),
    excluded_tags: Optional[list[str]] = Query(None),
    source_type: Optional[str] = Query(None, description="web, book, or other"),
    source_name: Optional[str] = Query(None, description="specific book or website name"),
    unrated: Optional[str] = Query(None, description="include or exclude unrated recipes"),
    has_photo: Optional[str] = Query(None, description="include or exclude recipes with a photo"),
    has_url: Optional[str] = Query(None, description="include or exclude recipes with a URL"),
    has_book: Optional[str] = Query(None, description="include or exclude recipes with book info"),
    db: Session = Depends(get_db),
):
    service = RecipeService(db)
    return service.get_recipes(
        skip=skip,
        limit=limit,
        min_rating=min_rating,
        ingredient=ingredient,
        q=q,
        sort_by=sort_by,
        tags=tags,
        excluded_tags=excluded_tags,
        source_type=source_type,
        source_name=source_name,
        unrated=unrated,
        has_photo=has_photo,
        has_url=has_url,
        has_book=has_book
    )

@router.post("", response_model=schemas.Recipe)
def create_recipe(recipe: schemas.RecipeCreate, db: Session = Depends(get_db)):
    service = RecipeService(db)
    return service.create_recipe(recipe)

@router.put("/{recipe_id}", response_model=schemas.Recipe)
def update_recipe(recipe_id: int, recipe_update: schemas.RecipeUpdate, db: Session = Depends(get_db)):
    service = RecipeService(db)
    updated = service.update_recipe(recipe_id, recipe_update)
    if not updated:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return updated

@router.delete("/{recipe_id}")
def delete_recipe(recipe_id: int, db: Session = Depends(get_db)):
    service = RecipeService(db)
    if not service.delete_recipe(recipe_id):
        raise HTTPException(status_code=404, detail="Recipe not found")
    return {"message": "Recipe deleted"}

@router.post("/{recipe_id}/tags")
def add_tag_to_recipe(recipe_id: int, tag: schemas.TagCreate, db: Session = Depends(get_db)):
    service = RecipeService(db)
    tag_obj = service.add_tag(recipe_id, tag.name)
    if not tag_obj:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return {"message": "Tag added", "tag": {"id": tag_obj.id, "name": tag_obj.name}}

@router.delete("/{recipe_id}/tags/{tag_name}")
def remove_tag_from_recipe(recipe_id: int, tag_name: str, db: Session = Depends(get_db)):
    service = RecipeService(db)
    if not service.remove_tag(recipe_id, tag_name):
        raise HTTPException(status_code=404, detail="Recipe or tag not found")
    return {"message": "Tag removed"}

@router.post("/upload-image/{recipe_id}")
async def upload_image(recipe_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    service = RecipeService(db)
    recipe = service.get_recipe(recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    img_service = ImageService()
    image_url = img_service.save_upload(file, recipe_id)
    
    service.update_recipe(recipe_id, schemas.RecipeUpdate(image_url=image_url))
    
    return {"image_url": image_url}

@router.post("/download-image/{recipe_id}")
def download_image(recipe_id: int, payload: dict, db: Session = Depends(get_db)):
    service = RecipeService(db)
    recipe = service.get_recipe(recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    url = payload.get("url")
    if not url:
        raise HTTPException(status_code=400, detail="Missing url")
    
    img_service = ImageService()
    image_url = img_service.download_from_url(url, recipe_id)
    
    service.update_recipe(recipe_id, schemas.RecipeUpdate(image_url=image_url))
    return {"image_url": image_url}

@router.get("/duplicates")
def find_duplicate_recipes(
    min_title: float = Query(0.85, ge=0.0, le=1.0),
    min_ingredients: float = Query(0.6, ge=0.0, le=1.0),
    limit_pairs: int = Query(200, ge=1, le=5000),
    db: Session = Depends(get_db)
):
    service = RecipeService(db)
    return service.find_duplicates(min_title, min_ingredients, limit_pairs)
