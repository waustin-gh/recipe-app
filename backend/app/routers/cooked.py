from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app import models, schemas
from app.dependencies import get_db
from app.services.cooked_meal_service import CookedMealService
from typing import Optional

router = APIRouter(
    prefix="/cooked",
    tags=["cooked"],
)


@router.post("", response_model=schemas.CookedMeal)
def add_cooked(meal: schemas.CookedMealCreate, db: Session = Depends(get_db)):
    service = CookedMealService(db)
    try:
        return service.add_meal(meal)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/week")
def get_cooked_week(db: Session = Depends(get_db)):
    service = CookedMealService(db)
    return {"meals": service.get_week_meals()}


@router.get("/summary")
def get_cooked_summary(db: Session = Depends(get_db)):
    service = CookedMealService(db)
    return {"summary": service.get_summary()}


@router.get("/counts")
def get_cooked_counts(
    window: Optional[str] = Query("all", description="one of: week, month, 3m, 6m, year, all"),
    db: Session = Depends(get_db),
):
    service = CookedMealService(db)
    return service.get_counts(window or "all")
