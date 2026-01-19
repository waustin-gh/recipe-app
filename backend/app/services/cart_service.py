from __future__ import annotations
from sqlalchemy.orm import Session
from app import models, schemas
from typing import Optional


class CartService:
    def __init__(self, db: Session):
        self.db = db

    def get_items(self) -> list[dict[str, object]]:
        items = self.db.query(models.CartItem).all()
        out: list[dict[str, object]] = []
        for i in items:
            out.append(
                {
                    "id": i.id,
                    "recipe_id": i.recipe_id,
                    "scale": (i.scale or 10) / 10.0,
                    "recipe": i.recipe,
                }
            )
        return out

    def add_item(self, item: schemas.CartItemCreate) -> dict[str, object]:
        recipe = self.db.query(models.Recipe).filter(models.Recipe.id == item.recipe_id).first()
        if not recipe:
            raise ValueError("Recipe not found")

        tenths = 10
        if item.scale is not None:
            try:
                tenths = int(round(float(item.scale) * 10))
                tenths = max(1, min(100, tenths))
            except Exception:
                tenths = 10

        cart_item = models.CartItem(recipe_id=item.recipe_id, scale=tenths)
        self.db.add(cart_item)
        self.db.commit()
        self.db.refresh(cart_item)

        return {
            "id": cart_item.id,
            "recipe_id": cart_item.recipe_id,
            "scale": (cart_item.scale or 10) / 10.0,
            "recipe": cart_item.recipe,
        }

    def remove_item(self, item_id: int) -> bool:
        item = self.db.query(models.CartItem).filter(models.CartItem.id == item_id).first()
        if not item:
            return False

        self.db.delete(item)
        self.db.commit()
        return True

    def update_scale(self, item_id: int, scale: float) -> Optional[dict[str, object]]:
        item = self.db.query(models.CartItem).filter(models.CartItem.id == item_id).first()
        if not item:
            return None

        try:
            tenths = int(round(float(scale) * 10))
        except Exception:
            raise ValueError("Invalid scale")
        tenths = max(1, min(100, tenths))
        item.scale = tenths
        self.db.commit()
        self.db.refresh(item)

        return {
            "id": item.id,
            "recipe_id": item.recipe_id,
            "scale": (item.scale or 10) / 10.0,
            "recipe": item.recipe,
        }

    def clear_cart(self) -> None:
        self.db.query(models.CartItem).delete()
        self.db.commit()
