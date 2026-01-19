from __future__ import annotations
from sqlalchemy.orm import Session
from app import models
from app.services.ingredient_parser import IngredientParser
from typing import Optional


class SuggestionService:
    def __init__(self, db: Session, parser: Optional[IngredientParser] = None):
        self.db = db
        self.parser = parser or IngredientParser()
        self.staples = {"salt", "pepper", "olive oil", "oil", "evoo"}

    def get_suggestions(self) -> list[dict[str, object]]:
        larder_items = self.db.query(models.LarderItem).all()
        synonyms: dict[str, str] = {}
        for s in self.db.query(models.Synonym).all():
            alias = self.parser.clean_item(s.alias or "")
            canonical = self.parser.clean_item(s.canonical or "")
            if alias and canonical:
                synonyms[alias] = canonical

        larder_set = self._build_larder_set(larder_items, synonyms)
        larder_non_implicit = {n for n in larder_set if n not in self.staples}

        out: list[dict[str, object]] = []
        recipes = self.db.query(models.Recipe).all()

        for r in recipes:
            if not r.ingredients:
                continue

            recipe_items = self._extract_recipe_items(r, synonyms)
            if not recipe_items:
                continue

            num_common = len(recipe_items & larder_non_implicit)
            missing_non_implicit = recipe_items - larder_non_implicit
            missing_set = recipe_items - larder_set

            out.append(
                {
                    "recipe_id": r.id,
                    "title": r.title,
                    "rating": r.rating or 0.0,
                    "missing_non_implicit": len(missing_non_implicit),
                    "missing_count": len(missing_set),
                    "missing": list(missing_set),
                    "common_count": num_common,
                }
            )

        out.sort(key=lambda x: (-int(x["common_count"]), int(x["missing_non_implicit"]), -float(x["rating"])))
        return out

    def _build_larder_set(self, larder_items: list[models.LarderItem], synonyms: dict[str, str]) -> set[str]:
        larder_set: set[str] = set()
        for li in larder_items:
            clean_name = self.parser.clean_item(li.name)
            name = self._normalize_item(clean_name, synonyms)
            if name:
                larder_set.add(name)
        return larder_set

    def _extract_recipe_items(self, recipe: models.Recipe, synonyms: dict[str, str]) -> set[str]:
        recipe_items: set[str] = set()
        for ing in recipe.ingredients:
            item, _, _ = self.parser.parse(ing.name)
            if not item:
                continue
            name = self._normalize_item(item, synonyms)
            if name:
                recipe_items.add(name)
        return recipe_items

    def _normalize_item(self, s: str, synonyms: dict[str, str]) -> str:
        s = self.parser.clean_item(s)
        if s.endswith("lemon"):
            s = "lemon"
        if s in synonyms:
            s = synonyms[s]
        if "olive oil" in s or "evoo" in s:
            s = "olive oil"
        elif "pepper" in s:
            s = "pepper"
        elif "salt" in s:
            s = "salt"
        return s
