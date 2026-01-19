from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.dependencies import get_db
from app.services.suggestion_service import SuggestionService
from app.services.larder_service import LarderService

router = APIRouter(
    tags=["larder"],
)


@router.get("/larder", response_model=list[schemas.LarderItem])
def get_larder(db: Session = Depends(get_db)):
    service = LarderService(db)
    return service.get_all()

@router.post("/larder", response_model=schemas.LarderItem)
def add_larder_item(item: schemas.LarderItemCreate, db: Session = Depends(get_db)):
    service = LarderService(db)
    try:
        return service.add_item(item)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/larder/{name}")
def remove_larder_item(name: str, db: Session = Depends(get_db)):
    service = LarderService(db)
    service.remove_item(name)
    return {"message": "Removed"}

@router.get("/suggested-recipes")
def suggested_recipes(db: Session = Depends(get_db)):
    service = SuggestionService(db)
    return {"suggestions": service.get_suggestions()}
