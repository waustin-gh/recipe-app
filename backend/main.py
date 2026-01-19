from __future__ import annotations
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os

from app.routers import recipes, cart, shopping_list, larder, cooked, tags, meta
from app.db_init import DatabaseInitializer

# Initialize Database
db_init = DatabaseInitializer()
db_init.init()

app = FastAPI(title="Recipe App API")

# Mount static files
os.makedirs("static/images", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# CORS Setup
origins = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://localhost:5174",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(recipes.router)
app.include_router(cart.router)
app.include_router(shopping_list.router)
app.include_router(larder.router)
app.include_router(cooked.router)
app.include_router(tags.router)
app.include_router(meta.router)

@app.get("/")
def read_root():
    return {"message": "Recipe App API"}
