from __future__ import annotations
from pydantic import BaseModel, ConfigDict
from typing import Optional, List


class IngredientBase(BaseModel):
    name: str


class IngredientCreate(IngredientBase):
    pass


class Ingredient(IngredientBase):
    id: int
    recipe_id: int

    model_config = ConfigDict(from_attributes=True)


class TagBase(BaseModel):
    name: str


class TagCreate(TagBase):
    pass


class Tag(TagBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class RecipeBase(BaseModel):
    title: str
    rating: Optional[int] = None
    instructions: Optional[str] = None
    image_url: Optional[str] = None
    notes: Optional[str] = None
    source_url: Optional[str] = None
    source_book: Optional[str] = None
    source_page: Optional[str] = None

class RecipeCreate(RecipeBase):
    ingredients: List[str]
    tags: Optional[List[str]] = []

class RecipeUpdate(BaseModel):
    title: Optional[str] = None
    rating: Optional[int] = None
    instructions: Optional[str] = None
    image_url: Optional[str] = None
    delete_image: Optional[bool] = None
    notes: Optional[str] = None
    source_url: Optional[str] = None
    source_book: Optional[str] = None
    source_page: Optional[str] = None
    ingredients: Optional[List[str]] = None

class Recipe(RecipeBase):
    id: int
    ingredients: List[Ingredient]
    tags: List[Tag] = []

    model_config = ConfigDict(from_attributes=True)


class CartItemBase(BaseModel):
    recipe_id: int
    scale: Optional[float] = 1.0

class CartItemCreate(CartItemBase):
    pass


class CartItem(CartItemBase):
    id: int
    recipe: Recipe

    model_config = ConfigDict(from_attributes=True)


class LarderItem(BaseModel):
    id: int
    name: str
    qty: Optional[float] = None
    unit: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class LarderItemCreate(BaseModel):
    name: str
    qty: Optional[float] = None
    unit: Optional[str] = None

class Synonym(BaseModel):
    id: int
    alias: str
    canonical: str

    model_config = ConfigDict(from_attributes=True)


class SynonymCreate(BaseModel):
    alias: str
    canonical: str


class CookedMeal(BaseModel):
    id: int
    recipe_id: int
    cooked_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CookedMealCreate(BaseModel):
    recipe_id: int
