from __future__ import annotations
from math import isfinite
from app import models
from .ingredient_parser import IngredientParser
from typing import Optional


class ShoppingListService:
    def __init__(self, parser: Optional[IngredientParser] = None, synonyms: Optional[dict[str, str]] = None):
        self.parser = parser or IngredientParser()
        self.vol_to_tsp = {"tsp": 1.0, "tbsp": 3.0, "cup": 48.0}
        self.mass_to_oz = {"oz": 1.0, "lb": 16.0}
        self.mass_to_g = {"g": 1.0, "kg": 1000.0}
        self.synonyms: dict[str, str] = {}
        if synonyms:
            for alias, canonical in synonyms.items():
                a = self.parser.clean_item(alias or "")
                c = self.parser.clean_item(canonical or "")
                if a and c:
                    self.synonyms[a] = c

    def generate(self, cart_items: list[models.CartItem]) -> list[str]:
        agg: dict[tuple[str, str], float] = {}
        notes: dict[str, float] = {}

        for ci in cart_items:
            scale = (ci.scale or 10) / 10.0

            for ing in ci.recipe.ingredients:
                item, qty, unit = self.parser.parse(ing.name)

                if item and isfinite(qty):
                    normalized_item = self._normalize_item(item)
                    key_unit = unit or ""
                    norm_qty = qty

                    if unit in self.vol_to_tsp:
                        key_unit = "tsp"
                        norm_qty = qty * self.vol_to_tsp[unit]
                    elif unit in self.mass_to_oz:
                        key_unit = "oz"
                        norm_qty = qty * self.mass_to_oz[unit]
                    elif unit in self.mass_to_g:
                        key_unit = "g"
                        norm_qty = qty * self.mass_to_g[unit]

                    key = (normalized_item, key_unit)
                    agg[key] = agg.get(key, 0.0) + norm_qty * scale
                else:
                    item_name = item or ing.name.strip()
                    notes[item_name] = notes.get(item_name, 0.0) + scale

        return self._format_output(agg, notes)

    def _normalize_item(self, s: str) -> str:
        name = self.parser.clean_item(s)
        if name in self.synonyms:
            name = self.synonyms[name]
        return name

    def _format_output(self, agg: dict[tuple[str, str], float], notes: dict[str, float]) -> list[str]:
        out: list[str] = []

        for (item, unit), qty in sorted(agg.items()):
            if not unit:
                out.append(f"{self._fmt_num(qty)} {item}")
            else:
                formatted_line = self._format_aggregated_item(item, unit, qty)
                out.append(formatted_line)

        for item, count in sorted(notes.items()):
            if abs(count - round(count)) < 1e-9:
                c = int(round(count))
                out.append(item if c == 1 else f"{item} ×{c}")
            else:
                out.append(f"{item} ×{count:.1f}")

        return out

    def _format_aggregated_item(self, item: str, unit: str, qty: float) -> str:
        if unit == "tsp":
            if qty >= 48:
                v = qty / 48.0
                return f"{self._fmt_num(v)} cup {item}"
            elif qty >= 3:
                v = qty / 3.0
                return f"{self._fmt_num(v)} tbsp {item}"
            else:
                return f"{self._fmt_num(qty)} tsp {item}"
        elif unit == "oz":
            if qty >= 16:
                v = qty / 16.0
                return f"{self._fmt_num(v)} lb {item}"
            else:
                return f"{self._fmt_num(qty)} oz {item}"
        elif unit == "g":
            if qty >= 1000:
                v = qty / 1000.0
                return f"{self._fmt_num(v)} kg {item}"
            else:
                return f"{self._fmt_num(qty)} g {item}"
        else:
            return f"{self._fmt_num(qty)} {unit} {item}"

    def _fmt_num(self, v: float) -> str:
        v = round(v, 2)
        if abs(v - round(v)) < 1e-9:
            return str(int(round(v)))
        return f"{v:.2g}"
