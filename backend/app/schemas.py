from pydantic import BaseModel
from typing import List, Optional

class IngredientBase(BaseModel):
    name: str

class IngredientCreate(IngredientBase):
    pass

class Ingredient(IngredientBase):
    id: int
    recipe_id: int

    class Config:
        from_attributes = True

class TagBase(BaseModel):
    name: str

class TagCreate(TagBase):
    pass

class Tag(TagBase):
    id: int

    class Config:
        from_attributes = True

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

    class Config:
        from_attributes = True

class CartItemBase(BaseModel):
    recipe_id: int
    scale: Optional[float] = 1.0

class CartItemCreate(CartItemBase):
    pass

class CartItem(CartItemBase):
    id: int
    recipe: Recipe

    class Config:
        from_attributes = True
