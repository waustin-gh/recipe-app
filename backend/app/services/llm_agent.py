from __future__ import annotations
import json
import logging
from typing import Optional, Protocol, Any
from pydantic import BaseModel, Field

# We use conditional import or assume openai is installed.
# In a real scenario, we'd add it to requirements.txt.
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None  # type: ignore

logger = logging.getLogger(__name__)

class ParsedIngredient(BaseModel):
    """
    Structured output for an ingredient.
    """
    item: str = Field(..., description="The canonical name of the ingredient (e.g. 'green onion' instead of 'scallions'). Singular form.")
    quantity: float = Field(..., description="The numeric quantity. Use 0 if not specified or implicit (e.g. 'a pinch').")
    unit: Optional[str] = Field(None, description="The unit of measure (e.g. 'cup', 'oz', 'g'). Normalized to standard abbreviations if possible.")
    confidence: float = Field(..., description="Confidence score between 0.0 and 1.0", ge=0.0, le=1.0)
    original_text: str = Field(..., description="The original text that was parsed.")

class IngredientAgent(Protocol):
    """
    Interface for an LLM-based ingredient agent.
    Follows dependency inversion principle: high-level modules should not depend on low-level modules.
    """
    def parse(self, text: str, known_synonyms: Optional[dict[str, str]] = None) -> ParsedIngredient:
        ...

class OpenAILikeAgent:
    """
    Concrete implementation using an OpenAI-compatible API.
    This supports:
    - OpenAI (GPT-4, etc.)
    - Groq (Llama 3, Mixtral)
    - Ollama (Phi-3, Llama 3 locally)
    - vLLM / TGI endpoints
    """
    def __init__(
        self, 
        base_url: str = "http://localhost:11434/v1", 
        api_key: str = "ollama", 
        model: str = "phi3:mini"
    ):
        if OpenAI is None:
            raise ImportError("The 'openai' package is required for OpenAILikeAgent. Please install it.")
            
        self.client = OpenAI(base_url=base_url, api_key=api_key)
        self.model = model

    def parse(self, text: str, known_synonyms: Optional[dict[str, str]] = None) -> ParsedIngredient:
        """
        Parses the ingredient string using the LLM.
        """
        synonym_context = ""
        if known_synonyms:
            # We provide a small sample or relevant synonyms if possible, 
            # but for a simple agent, we might just instruct it generally 
            # or inject specific ones if the list isn't huge.
            # For now, we'll keep it generic to avoid context window bloat, 
            # or maybe just mention common ones.
            pass

        system_prompt = (
            "You are a precise ingredient parsing agent. "
            "Your goal is to extract the item name, quantity, and unit from a recipe ingredient string. "
            "You must also CANONICALIZE the item name (e.g., 'scallions' -> 'green onion', 'cilantro' -> 'coriander' if appropriate for the region, but prefer common US terms). "
            "Return the result as a valid JSON object matching the specified schema. "
            "If the quantity is a fraction like '1/2', convert it to a decimal (0.5). "
            "If no unit is specified, return null for unit. "
            "Always singularize the item name."
        )

        user_prompt = f"Parse this ingredient: \"{text}\""

        # Using JSON mode if available (supported by Llama 3 and Phi-3 usually via specific prompting or API params)
        # For broad compatibility, we ask for JSON in the prompt and try to parse it.
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1, # Low temperature for deterministic output
                response_format={"type": "json_object"} # Valid for OpenAI/Groq/Ollama(recent)
            )
            
            content = response.choices[0].message.content
            if not content:
                raise ValueError("Empty response from LLM")

            data = json.loads(content)
            
            # Map JSON to our Pydantic model
            # We handle potential schema mismatches gracefully-ish
            return ParsedIngredient(
                item=data.get("item", text),
                quantity=float(data.get("quantity", 0)),
                unit=data.get("unit"),
                confidence=data.get("confidence", 1.0),
                original_text=text
            )

        except Exception as e:
            logger.error(f"LLM parsing failed for '{text}': {e}")
            # Fallback or re-raise. For an agent interface, we might want to return a low-confidence result.
            return ParsedIngredient(
                item=text,
                quantity=0.0,
                unit=None,
                confidence=0.0,
                original_text=text
            )
