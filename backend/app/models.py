from __future__ import annotations
from sqlalchemy import Column, Integer, String, ForeignKey, Text
from sqlalchemy.orm import relationship
from .database import Base

class Recipe(Base):
    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    rating = Column(Integer, nullable=True)
    instructions = Column(Text, nullable=True)
    image_url = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    
    # New fields for source tracking
    source_url = Column(String, nullable=True)
    source_book = Column(String, nullable=True)
    source_page = Column(String, nullable=True)

    ingredients = relationship("Ingredient", back_populates="recipe", cascade="all, delete-orphan")
    cart_items = relationship("CartItem", back_populates="recipe", cascade="all, delete-orphan")
    tags = relationship("Tag", secondary="recipe_tags", back_populates="recipes")
    cooked_meals = relationship("CookedMeal", back_populates="recipe", cascade="all, delete-orphan")

class Tag(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)

    recipes = relationship("Recipe", secondary="recipe_tags", back_populates="tags")

class RecipeTag(Base):
    __tablename__ = "recipe_tags"

    recipe_id = Column(Integer, ForeignKey("recipes.id"), primary_key=True)
    tag_id = Column(Integer, ForeignKey("tags.id"), primary_key=True)


class Ingredient(Base):
    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String) 
    recipe_id = Column(Integer, ForeignKey("recipes.id"))

    recipe = relationship("Recipe", back_populates="ingredients")

class CartItem(Base):
    __tablename__ = "cart_items"
    
    id = Column(Integer, primary_key=True, index=True)
    recipe_id = Column(Integer, ForeignKey("recipes.id"))
    scale = Column(Integer, default=10)
    
    recipe = relationship("Recipe", back_populates="cart_items")

class LarderItem(Base):
    __tablename__ = "larder_items"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    qty = Column(Integer, default=0)  # store tenths for decimals similar to CartItem
    unit = Column(String, nullable=True)

class Synonym(Base):
    __tablename__ = "synonyms"
    id = Column(Integer, primary_key=True, index=True)
    alias = Column(String, unique=True, index=True)
    canonical = Column(String, index=True)

from sqlalchemy import DateTime
from datetime import datetime

class CookedMeal(Base):
    __tablename__ = "cooked_meals"
    id = Column(Integer, primary_key=True, index=True)
    recipe_id = Column(Integer, ForeignKey("recipes.id"))
    cooked_at = Column(DateTime, default=datetime.utcnow)
    recipe = relationship("Recipe", back_populates="cooked_meals")
