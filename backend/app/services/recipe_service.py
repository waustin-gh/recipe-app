from __future__ import annotations
from difflib import SequenceMatcher
from itertools import combinations
from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app import models, schemas


class RecipeService:
    def __init__(self, db: Session):
        self.db = db

    def get_recipes(
        self,
        skip: int = 0,
        limit: int = 100,
        min_rating: Optional[int] = None,
        ingredient: Optional[str] = None,
        q: Optional[str] = None,
        sort_by: Optional[str] = None,
        tags: Optional[list[str]] = None,
        excluded_tags: Optional[list[str]] = None,
        source_type: Optional[str] = None,
        source_name: Optional[str] = None,
        unrated: Optional[str] = None,
        has_photo: Optional[str] = None,
        has_url: Optional[str] = None,
        has_book: Optional[str] = None,
    ) -> list[models.Recipe]:
        query = self.db.query(models.Recipe)

        if min_rating is not None:
            query = query.filter(models.Recipe.rating >= min_rating)

        if ingredient:
            term = f"%{ingredient.strip()}%"
            query = query.join(models.Ingredient).filter(models.Ingredient.name.ilike(term))

        if q:
            term = f"%{q.strip()}%"
            query = query.filter(
                or_(
                    models.Recipe.title.ilike(term),
                    models.Recipe.instructions.ilike(term),
                    models.Recipe.notes.ilike(term),
                )
            )

        if tags:
            names = [t.strip().lower() for t in tags if t.strip()]
            if names:
                query = query.join(models.Recipe.tags).filter(models.Tag.name.in_(names))

        if excluded_tags:
            names = [t.strip().lower() for t in excluded_tags if t.strip()]
            if names:
                query = query.filter(~models.Recipe.tags.any(models.Tag.name.in_(names)))

        if source_type:
            st = source_type.strip().lower()
            if st == "web":
                query = query.filter(models.Recipe.source_url.isnot(None))
            elif st == "book":
                query = query.filter(models.Recipe.source_book.isnot(None))
            elif st == "other":
                query = query.filter(
                    models.Recipe.source_url.is_(None),
                    models.Recipe.source_book.is_(None),
                )

        if source_name:
            term = f"%{source_name.strip()}%"
            query = query.filter(
                or_(
                    models.Recipe.source_url.ilike(term),
                    models.Recipe.source_book.ilike(term),
                )
            )

        if unrated:
            u = unrated.strip().lower()
            if u == "exclude":
                query = query.filter(models.Recipe.rating.isnot(None))
            elif u == "only":
                query = query.filter(models.Recipe.rating.is_(None))

        if has_photo:
            v = has_photo.strip().lower()
            if v == "include":
                query = query.filter(models.Recipe.image_url.isnot(None))
            elif v == "exclude":
                query = query.filter(models.Recipe.image_url.is_(None))

        if has_url:
            v = has_url.strip().lower()
            if v == "include":
                query = query.filter(models.Recipe.source_url.isnot(None))
            elif v == "exclude":
                query = query.filter(models.Recipe.source_url.is_(None))

        if has_book:
            v = has_book.strip().lower()
            if v == "include":
                query = query.filter(models.Recipe.source_book.isnot(None))
            elif v == "exclude":
                query = query.filter(models.Recipe.source_book.is_(None))

        if sort_by:
            key = sort_by.strip().lower()
            if key == "title":
                query = query.order_by(models.Recipe.title.asc())
            elif key in ("-title", "title_desc"):
                query = query.order_by(models.Recipe.title.desc())
            elif key in ("rating", "rating_desc"):
                query = query.order_by(models.Recipe.rating.desc())
            elif key == "rating_asc":
                query = query.order_by(models.Recipe.rating.asc())
        else:
            query = query.order_by(models.Recipe.id.asc())

        return query.offset(skip).limit(limit).all()

    def get_recipe(self, recipe_id: int) -> models.Optional[Recipe]:
        return self.db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()

    def create_recipe(self, data: schemas.RecipeCreate) -> models.Recipe:
        recipe = models.Recipe(
            title=data.title,
            rating=data.rating,
            instructions=data.instructions,
            image_url=data.image_url,
            notes=data.notes,
            source_url=data.source_url,
            source_book=data.source_book,
            source_page=data.source_page,
        )
        self.db.add(recipe)
        self.db.commit()
        self.db.refresh(recipe)

        for name in data.ingredients or []:
            n = (name or "").strip()
            if not n:
                continue
            ingredient = models.Ingredient(name=n, recipe_id=recipe.id)
            self.db.add(ingredient)

        for tag_name in data.tags or []:
            t = (tag_name or "").strip().lower()
            if not t:
                continue
            tag = self.db.query(models.Tag).filter(models.Tag.name == t).first()
            if not tag:
                tag = models.Tag(name=t)
                self.db.add(tag)
                self.db.flush()
            if tag not in recipe.tags:
                recipe.tags.append(tag)

        self.db.commit()
        self.db.refresh(recipe)
        return recipe

    def update_recipe(self, recipe_id: int, data: schemas.RecipeUpdate) -> models.Optional[Recipe]:
        recipe = self.get_recipe(recipe_id)
        if not recipe:
            return None

        if data.title is not None:
            recipe.title = data.title
        if data.rating is not None:
            recipe.rating = data.rating
        if data.instructions is not None:
            recipe.instructions = data.instructions
        if data.image_url is not None:
            recipe.image_url = data.image_url
        if data.delete_image:
            recipe.image_url = None
        if data.notes is not None:
            recipe.notes = data.notes
        if data.source_url is not None:
            recipe.source_url = data.source_url
        if data.source_book is not None:
            recipe.source_book = data.source_book
        if data.source_page is not None:
            recipe.source_page = data.source_page

        if data.ingredients is not None:
            for existing in list(recipe.ingredients):
                self.db.delete(existing)
            self.db.flush()
            for name in data.ingredients:
                n = (name or "").strip()
                if not n:
                    continue
                ingredient = models.Ingredient(name=n, recipe_id=recipe.id)
                self.db.add(ingredient)

        self.db.commit()
        self.db.refresh(recipe)
        return recipe

    def delete_recipe(self, recipe_id: int) -> bool:
        recipe = self.get_recipe(recipe_id)
        if not recipe:
            return False
        self.db.delete(recipe)
        self.db.commit()
        return True

    def add_tag(self, recipe_id: int, tag_name: str) -> models.Optional[Tag]:
        recipe = self.get_recipe(recipe_id)
        if not recipe:
            return None
        name = tag_name.strip().lower()
        if not name:
            return None
        tag = self.db.query(models.Tag).filter(models.Tag.name == name).first()
        if not tag:
            tag = models.Tag(name=name)
            self.db.add(tag)
            self.db.flush()
        if tag not in recipe.tags:
            recipe.tags.append(tag)
            self.db.commit()
            self.db.refresh(recipe)
        return tag

    def remove_tag(self, recipe_id: int, tag_name: str) -> bool:
        recipe = self.get_recipe(recipe_id)
        if not recipe:
            return False
        name = tag_name.strip().lower()
        if not name:
            return False
        tag = None
        for t in list(recipe.tags):
            if (t.name or "").strip().lower() == name:
                tag = t
                break
        if not tag:
            return False
        recipe.tags.remove(tag)
        self.db.commit()
        return True

    def find_duplicates(
        self,
        min_title: float,
        min_ingredients: float,
        limit_pairs: int,
    ) -> list[dict[str, object]]:
        recipes = self.db.query(models.Recipe).all()
        pairs: list[dict[str, object]] = []

        for r1, r2 in combinations(recipes, 2):
            title1 = (r1.title or "").strip().lower()
            title2 = (r2.title or "").strip().lower()
            if not title1 or not title2:
                continue
            title_similarity = SequenceMatcher(None, title1, title2).ratio()
            if title_similarity < min_title:
                continue

            items1 = self._ingredient_set(r1)
            items2 = self._ingredient_set(r2)
            if not items1 or not items2:
                continue

            inter = len(items1 & items2)
            union = len(items1 | items2)
            if union == 0:
                continue
            ingredient_similarity = inter / union
            if ingredient_similarity < min_ingredients:
                continue

            pairs.append(
                {
                    "recipe1_id": r1.id,
                    "recipe2_id": r2.id,
                    "title1": r1.title,
                    "title2": r2.title,
                    "title_similarity": title_similarity,
                    "ingredient_similarity": ingredient_similarity,
                }
            )

        pairs.sort(
            key=lambda p: (-float(p["ingredient_similarity"]), -float(p["title_similarity"]))
        )
        return pairs[:limit_pairs]

    def _ingredient_set(self, recipe: models.Recipe) -> set[str]:
        items: set[str] = set()
        for ing in recipe.ingredients:
            name = (ing.name or "").strip().lower()
            if not name:
                continue
            items.add(name)
        return items

