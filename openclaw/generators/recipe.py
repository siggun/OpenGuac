"""Recipe generation using local LLM via Ollama."""

from __future__ import annotations

import json
import logging
import uuid

import ollama

from openclaw.config import OllamaConfig
from openclaw.models import Cuisine, Difficulty, Recipe
from openclaw.utils.prompts import RECIPE_GENERATION_PROMPT, RECIPE_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class RecipeGenerator:
    """Generates structured recipes using a local LLM through Ollama."""

    def __init__(self, config: OllamaConfig) -> None:
        self.config = config
        self.client = ollama.Client(host=config.host)

    def generate(
        self,
        cuisine: Cuisine | None = None,
        difficulty: Difficulty | None = None,
        max_duration: int = 60,
    ) -> Recipe:
        """Generate a new recipe.

        Args:
            cuisine: Type of cuisine. Random if not specified.
            difficulty: Recipe difficulty. Random if not specified.
            max_duration: Maximum video duration in seconds.

        Returns:
            A validated Recipe object.
        """
        import random

        if cuisine is None:
            cuisine = random.choice(list(Cuisine))
        if difficulty is None:
            difficulty = random.choice(list(Difficulty))

        prompt = RECIPE_GENERATION_PROMPT.format(
            cuisine=cuisine.value,
            difficulty=difficulty.value,
            max_duration=max_duration,
        )

        logger.info(
            "Generating %s %s recipe (max %ds)...",
            difficulty.value,
            cuisine.value,
            max_duration,
        )

        response = self.client.chat(
            model=self.config.model,
            messages=[
                {"role": "system", "content": RECIPE_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            options={
                "temperature": self.config.temperature,
            },
        )

        raw_text = response["message"]["content"]
        recipe_data = self._parse_response(raw_text)

        recipe_data["id"] = uuid.uuid4().hex[:12]
        recipe = Recipe(**recipe_data)

        logger.info("Generated recipe: %s (id=%s)", recipe.title, recipe.id)
        return recipe

    def _parse_response(self, text: str) -> dict:
        """Parse LLM response into a recipe dict, handling common issues."""
        text = text.strip()

        # Strip markdown code blocks if present
        if text.startswith("```"):
            lines = text.split("\n")
            # Remove first line (```json) and last line (```)
            lines = [l for l in lines[1:] if l.strip() != "```"]
            text = "\n".join(lines)

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Try to find JSON object in the response
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(text[start:end])
            raise ValueError(f"Could not parse recipe JSON from LLM response: {text[:200]}")
