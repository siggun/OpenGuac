"""Image generation using Stable Diffusion via HuggingFace diffusers."""

from __future__ import annotations

import logging
from pathlib import Path

from openclaw.config import ImageGenConfig
from openclaw.models import Recipe
from openclaw.utils.prompts import FINAL_DISH_PROMPT, TITLE_CARD_PROMPT

logger = logging.getLogger(__name__)


class ImageGenerator:
    """Generates food photography images using Stable Diffusion."""

    def __init__(self, config: ImageGenConfig) -> None:
        self.config = config
        self._pipe = None

    @property
    def pipe(self):
        """Lazy-load the diffusion pipeline (heavy on memory)."""
        if self._pipe is None:
            logger.info("Loading Stable Diffusion model: %s", self.config.model_id)
            import torch
            from diffusers import DiffusionPipeline

            dtype = torch.float16 if self.config.device == "cuda" else torch.float32

            self._pipe = DiffusionPipeline.from_pretrained(
                self.config.model_id,
                torch_dtype=dtype,
                use_safetensors=True,
            )
            self._pipe.to(self.config.device)

            # Memory optimization
            if self.config.device == "cuda":
                self._pipe.enable_attention_slicing()

            logger.info("Stable Diffusion model loaded on %s", self.config.device)
        return self._pipe

    def generate_image(self, prompt: str, output_path: Path, negative_prompt: str | None = None) -> Path:
        """Generate a single image from a prompt.

        Args:
            prompt: Text description of the image to generate.
            output_path: Where to save the generated image.
            negative_prompt: What to avoid in the image.

        Returns:
            Path to the saved image.
        """
        if negative_prompt is None:
            negative_prompt = (
                "text, watermark, logo, blurry, low quality, distorted, "
                "deformed, ugly, oversaturated, cartoon, anime, drawing"
            )

        logger.info("Generating image: %s", prompt[:80])

        image = self.pipe(
            prompt=prompt,
            negative_prompt=negative_prompt,
            num_inference_steps=self.config.num_inference_steps,
            guidance_scale=self.config.guidance_scale,
            width=self.config.width,
            height=self.config.height,
        ).images[0]

        output_path.parent.mkdir(parents=True, exist_ok=True)
        image.save(str(output_path))
        logger.info("Saved image to %s", output_path)

        return output_path

    def generate_recipe_images(self, recipe: Recipe, output_dir: Path) -> list[Path]:
        """Generate all images for a recipe video.

        Generates:
        - Title card image
        - One image per cooking step
        - Final dish image

        Args:
            recipe: The recipe to generate images for.
            output_dir: Directory to save images.

        Returns:
            List of paths to generated images, in order.
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        images: list[Path] = []

        # Title card
        title_prompt = TITLE_CARD_PROMPT.format(
            title=recipe.title,
            cuisine=recipe.cuisine.value,
        )
        title_path = output_dir / "00_title.png"
        self.generate_image(title_prompt, title_path)
        images.append(title_path)

        # Step images
        for step in recipe.steps:
            step_path = output_dir / f"{step.order:02d}_step.png"
            self.generate_image(step.image_prompt, step_path)
            images.append(step_path)

        # Final dish
        final_prompt = FINAL_DISH_PROMPT.format(
            title=recipe.title,
            cuisine=recipe.cuisine.value,
        )
        final_path = output_dir / "99_final.png"
        self.generate_image(final_prompt, final_path)
        images.append(final_path)

        logger.info("Generated %d images for recipe: %s", len(images), recipe.title)
        return images
