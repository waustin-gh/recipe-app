from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.dependencies import get_db
from app.services.cart_service import CartService

router = APIRouter(
    prefix="/cart",
    tags=["cart"],
    responses={404: {"description": "Not found"}},
)


@router.get("", response_model=list[schemas.CartItem])
def get_cart(db: Session = Depends(get_db)):
    service = CartService(db)
    return service.get_items()

@router.post("", response_model=schemas.CartItem)
def add_to_cart(item: schemas.CartItemCreate, db: Session = Depends(get_db)):
    service = CartService(db)
    try:
        return service.add_item(item)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.delete("/{item_id}")
def remove_from_cart(item_id: int, db: Session = Depends(get_db)):
    service = CartService(db)
    if not service.remove_item(item_id):
        raise HTTPException(status_code=404, detail="Item not found")
    return {"message": "Item removed"}

@router.put("/{item_id}/scale", response_model=schemas.CartItem)
def update_cart_item_scale(item_id: int, payload: dict, db: Session = Depends(get_db)):
    service = CartService(db)
    scale = payload.get("scale")
    if scale is None:
        raise HTTPException(status_code=400, detail="Missing scale")
    
    try:
        item = service.update_scale(item_id, scale)
        if not item:
            raise HTTPException(status_code=404, detail="Item not found")
        return item
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("")
def clear_cart(db: Session = Depends(get_db)):
    service = CartService(db)
    service.clear_cart()
    return {"message": "Cart cleared"}
