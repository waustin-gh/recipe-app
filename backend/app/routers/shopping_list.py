from __future__ import annotations
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app import models
from app.dependencies import get_db
from app.services.shopping_list import ShoppingListService

router = APIRouter(
    prefix="/shopping-list",
    tags=["shopping-list"],
)

@router.get("")
def generate_shopping_list(db: Session = Depends(get_db)):
    cart_items = db.query(models.CartItem).all()
    synonyms = {s.alias: s.canonical for s in db.query(models.Synonym).all()}
    service = ShoppingListService(synonyms=synonyms)
    return {"shopping_list": service.generate(cart_items)}
