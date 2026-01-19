from __future__ import annotations
import re
from math import isfinite
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.services.llm_agent import IngredientAgent

class IngredientParser:
    """
    Responsible for parsing ingredient strings into structured data (item, quantity, unit).
    """
    
    UNIT_ALIASES = {
        "tsp": "tsp", "tsps": "tsp", "teaspoon": "tsp", "teaspoons": "tsp",
        "tbsp": "tbsp", "tbsps": "tbsp", "tablespoon": "tbsp", "tablespoons": "tbsp",
        "cup": "cup", "cups": "cup",
        "oz": "oz", "ounce": "oz", "ounces": "oz",
        "lb": "lb", "lbs": "lb", "pound": "lb", "pounds": "lb",
        "g": "g", "gram": "g", "grams": "g",
        "kg": "kg", "kilogram": "kg", "kilograms": "kg",
        "clove": "clove", "cloves": "clove",
        "can": "can", "cans": "can",
        "inch": "\"", "inches": "\"", "\"": "\"",
    }

    def __init__(self, agent: Optional[IngredientAgent] = None):
        self.agent = agent

    def parse(self, line: str, synonyms: Optional[dict[str, str]] = None) -> tuple[str, float, Optional[str]]:
        """
        Parses a line like "1 cup flour" into ("flour", 1.0, "cup").
        """
        t = line.strip()
        t = t.replace("½", "1/2").replace("¼", "1/4").replace("¾", "3/4").replace("”", " inch").replace("″", " inch")
        qty = float("nan")
        unit = None
        rest = t
        
        # Regex for "1 1/2 cup item" or "1 cup item" or "1.5 cup item"
        # Group 1: Quantity
        # Group 2: Unit (optional)
        # Group 3: Item
        m = re.match(r"^(\d+(?:\s\d+/\d+|/\d+|\.\d+)?)(?:\s*(?:to|-|–)\s*\d+(?:\s\d+/\d+|/\d+|\.\d+)?)?\s*(\w+)?\s*(.*)$", t)
        
        if m:
            qty = self._parse_qty_token(m.group(1))
            u = m.group(2)
            rest = m.group(3) or ""
            if u:
                u_l = u.lower()
                u_norm = self.UNIT_ALIASES.get(u_l)
                if u_norm:
                    unit = u_norm
                else:
                    # If unit is not recognized, it might be part of the item name
                    rest = (u + " " + rest).strip()
                    unit = None
        else:
            # Check for "a cup of..." or "half a..."
            m2 = re.match(r"^(a|an|half)\s+(\w+)?\s*(.*)$", t.lower())
            if m2:
                qty = self._parse_qty_token(m2.group(1))
                u = m2.group(2)
                rest = m2.group(3) or ""
                if u:
                    u_l = u.lower()
                    u_norm = self.UNIT_ALIASES.get(u_l)
                    if u_norm:
                        unit = u_norm
                    else:
                        rest = (u + " " + rest).strip()
                        unit = None
        
        # If no unit found yet, check for specific units in the rest of the string
        if not unit:
            for u_word in ["clove", "cloves", "can", "cans", "inch", "inches"]:
                if re.search(rf"\b{u_word}\b", rest.lower()):
                    unit = self.UNIT_ALIASES.get(u_word)
                    rest = re.sub(rf"\b{u_word}\b", " ", rest, flags=re.IGNORECASE).strip()
                    break
        
        item = self._clean_item(rest) if rest else self._clean_item(t)
        
        if unit == "clove" and "garlic" in item:
            item = "garlic"
        if item.endswith("lemon"):
            item = "lemon"
            
        # Fallback to LLM if parsing failed to get a quantity or item, and agent is available
        if self.agent and (not item or not isfinite(qty)):
            try:
                res = self.agent.parse(line, known_synonyms=synonyms)
                # Only use if confidence is high enough
                if res.confidence > 0.6:
                    return res.item, res.quantity, res.unit
            except Exception:
                # Log error or silently fail back to regex result
                pass
            
        return item, qty, unit

    def _parse_qty_token(self, s: str) -> float:
        s = s.strip()
        if re.match(r"^\d+\s+\d+/\d+$", s):
            parts = s.split()
            try:
                return float(parts[0]) + eval(parts[1].replace(" ", ""))
            except:
                return float("nan")
        if re.match(r"^\d+/\d+$", s):
            try:
                num, den = s.split("/")
                return float(num) / float(den)
            except:
                return float("nan")
        if re.match(r"^\d+(?:\.\d+)?$", s):
            try:
                return float(s)
            except:
                return float("nan")
        if s in {"a", "an"}:
            return 1.0
        if s == "half":
            return 0.5
        return float("nan")

    def _singularize(self, s: str) -> str:
        s = s.strip().lower()
        if s.endswith("ies"):
            return s[:-3] + "y"
        if s.endswith("sses") or s.endswith("us") or s.endswith("ss"):
            return s
        if s.endswith("s"):
            return s[:-1]
        return s

    def clean_item(self, s: str) -> str:
        return self._clean_item(s)

    def _clean_item(self, s: str) -> str:
        s = s.strip().lower()
        s = re.sub(r"[,\(\)]", " ", s)
        s = re.sub(r"\bof\b", " ", s)
        s = re.sub(r"\bsmall\b|\bmedium\b|\blarge\b|\bfresh\b|\bdried\b|\bchopped\b|\bminced\b|\bsliced\b|\bto taste\b", " ", s)
        s = re.sub(r"\s+", " ", s).strip()
        return self._singularize(s)
