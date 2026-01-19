from __future__ import annotations
from sqlalchemy.orm import Session
from app import models, schemas

class LarderService:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self) -> list[models.LarderItem]:
        return self.db.query(models.LarderItem).order_by(models.LarderItem.name.asc()).all()

    def add_item(self, item: schemas.LarderItemCreate) -> models.LarderItem:
        name = item.name.strip().lower()
        if not name:
            raise ValueError("Invalid name")
            
        existing = self.db.query(models.LarderItem).filter(models.LarderItem.name == name).first()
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
            self.db.commit()
            self.db.refresh(existing)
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
            
        self.db.add(li)
        self.db.commit()
        self.db.refresh(li)
        return li

    def remove_item(self, name: str) -> bool:
        n = name.strip().lower()
        item = self.db.query(models.LarderItem).filter(models.LarderItem.name == n).first()
        if item:
            self.db.delete(item)
            self.db.commit()
            return True
        return False
