from __future__ import annotations
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app import models, schemas
from app.dependencies import get_db

router = APIRouter(
    prefix="/tags",
    tags=["tags"],
)


@router.get("", response_model=list[schemas.Tag])
def read_tags(db: Session = Depends(get_db)):
    return db.query(models.Tag).filter(models.Tag.recipes.any()).all()
