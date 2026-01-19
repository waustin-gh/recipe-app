from __future__ import annotations
import sqlite3
import os
from app import models, database

class DatabaseInitializer:
    def __init__(self, db_path: str = "./recipes.db"):
        self.db_path = db_path

    def init(self):
        # Create tables
        models.Base.metadata.create_all(bind=database.engine)
        
        # Run migrations
        self._ensure_cart_scale_column()
        self._ensure_recipe_notes_column()
        self._ensure_larder_columns()
        self._ensure_default_larder_items()

    def _ensure_cart_scale_column(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                cur = conn.cursor()
                cur.execute("PRAGMA table_info(cart_items)")
                cols = [row[1] for row in cur.fetchall()]
                if "scale" not in cols:
                    cur.execute("ALTER TABLE cart_items ADD COLUMN scale INTEGER DEFAULT 10")
        except Exception as e:
            print("Failed to ensure scale column:", e)

    def _ensure_recipe_notes_column(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                cur = conn.cursor()
                cur.execute("PRAGMA table_info(recipes)")
                cols = [row[1] for row in cur.fetchall()]
                if "notes" not in cols:
                    cur.execute("ALTER TABLE recipes ADD COLUMN notes TEXT")
        except Exception as e:
            print("Failed to ensure notes column:", e)

    def _ensure_larder_columns(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                cur = conn.cursor()
                cur.execute("PRAGMA table_info(larder_items)")
                cols = [row[1] for row in cur.fetchall()]
                if "qty" not in cols:
                    cur.execute("ALTER TABLE larder_items ADD COLUMN qty INTEGER DEFAULT 0")
                if "unit" not in cols:
                    cur.execute("ALTER TABLE larder_items ADD COLUMN unit TEXT")
        except Exception as e:
            print("Failed to ensure larder columns:", e)

    def _ensure_default_larder_items(self):
        try:
            db = database.SessionLocal()
            defaults = ["salt", "pepper", "evoo", "oil"]
            for name in defaults:
                n = (name or "").strip().lower()
                if not n:
                    continue
                existing = db.query(models.LarderItem).filter(models.LarderItem.name == n).first()
                if not existing:
                    li = models.LarderItem(name=n)
                    db.add(li)
            db.commit()
        except Exception as e:
            print("Failed to ensure default larder items:", e)
        finally:
            try:
                db.close()
            except:
                pass
