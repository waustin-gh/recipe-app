from __future__ import annotations
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app import models, schemas
from typing import Optional


class CookedMealService:
    def __init__(self, db: Session):
        self.db = db

    def add_meal(self, meal: schemas.CookedMealCreate) -> models.CookedMeal:
        r = self.db.query(models.Recipe).filter(models.Recipe.id == meal.recipe_id).first()
        if not r:
            raise ValueError("Recipe not found")
        cm = models.CookedMeal(recipe_id=meal.recipe_id, cooked_at=datetime.utcnow())
        self.db.add(cm)
        self.db.commit()
        self.db.refresh(cm)
        return cm

    def get_week_meals(self) -> list[dict[str, object]]:
        now = datetime.utcnow()
        wd = now.weekday()
        start = datetime(now.year, now.month, now.day) - timedelta(days=wd)
        end = start + timedelta(days=7)

        meals = (
            self.db.query(models.CookedMeal)
            .filter(models.CookedMeal.cooked_at >= start, models.CookedMeal.cooked_at < end)
            .all()
        )
        out: list[dict[str, object]] = []
        for m in meals:
            r = self.db.query(models.Recipe).filter(models.Recipe.id == m.recipe_id).first()
            out.append(
                {
                    "id": m.id,
                    "recipe_id": m.recipe_id,
                    "title": r.title if r else "(deleted)",
                    "cooked_at": m.cooked_at.isoformat(),
                    "source_url": r.source_url if r else None,
                    "source_book": r.source_book if r else None,
                    "source_page": r.source_page if r else None,
                }
            )
        return out

    def get_summary(self) -> list[dict[str, object]]:
        meals = self.db.query(models.CookedMeal).all()
        counts: dict[int, int] = {}
        for m in meals:
            counts[m.recipe_id] = counts.get(m.recipe_id, 0) + 1
        out: list[dict[str, object]] = []
        for rid, c in counts.items():
            r = self.db.query(models.Recipe).filter(models.Recipe.id == rid).first()
            out.append(
                {
                    "recipe_id": rid,
                    "title": r.title if r else "(deleted)",
                    "count": c,
                    "source_url": r.source_url if r else None,
                    "source_book": r.source_book if r else None,
                    "source_page": r.source_page if r else None,
                }
            )
        out.sort(key=lambda x: (-int(x["count"]), str(x["title"]).lower()))
        return out

    def get_counts(self, window: str = "all") -> dict[str, object]:
        now = datetime.utcnow()
        start: Optional[datetime] = None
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

        counts: dict[int, int] = {}
        q = self.db.query(models.CookedMeal)
        if start is not None:
            q = q.filter(models.CookedMeal.cooked_at >= start)

        for m in q.all():
            counts[m.recipe_id] = counts.get(m.recipe_id, 0) + 1

        out = [{"recipe_id": rid, "count": c} for rid, c in counts.items()]
        return {"counts": out, "window": w}
