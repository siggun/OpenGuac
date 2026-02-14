"""Pydantic data models for the OpenClaw pipeline."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field


class Cuisine(str, Enum):
    MEXICAN = "mexican"
    ITALIAN = "italian"
    JAPANESE = "japanese"
    INDIAN = "indian"
    THAI = "thai"
    AMERICAN = "american"
    MEDITERRANEAN = "mediterranean"
    CHINESE = "chinese"
    KOREAN = "korean"
    FRENCH = "french"


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class Ingredient(BaseModel):
    name: str
    amount: str
    unit: str
    notes: str | None = None


class RecipeStep(BaseModel):
    order: int
    instruction: str
    duration_seconds: int = Field(ge=3, le=30)
    voiceover: str
    image_prompt: str


class Recipe(BaseModel):
    id: str = ""
    title: str
    hook: str = Field(description="Attention-grabbing opening line for the video")
    cuisine: Cuisine
    difficulty: Difficulty
    total_time_minutes: int
    servings: int
    ingredients: list[Ingredient]
    steps: list[RecipeStep]
    outro: str = Field(description="Closing line / call to action")
    tags: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)


class CaptionWord(BaseModel):
    word: str
    start: float
    end: float


class CaptionSegment(BaseModel):
    text: str
    start: float
    end: float
    words: list[CaptionWord] = Field(default_factory=list)


class GeneratedAssets(BaseModel):
    """Tracks all generated assets for a single recipe video."""

    recipe: Recipe
    images: list[Path] = Field(default_factory=list)
    audio_clips: list[Path] = Field(default_factory=list)
    full_audio: Path | None = None
    captions: list[CaptionSegment] = Field(default_factory=list)
    video: Path | None = None

    model_config = {"arbitrary_types_allowed": True}


class VideoMetadata(BaseModel):
    """Metadata for publishing to platforms."""

    title: str
    description: str
    hashtags: list[str]
    tags: list[str]
    thumbnail_path: Path | None = None

    model_config = {"arbitrary_types_allowed": True}


class PublishResult(BaseModel):
    platform: str
    success: bool
    video_id: str | None = None
    url: str | None = None
    error: str | None = None


class PipelineStatus(str, Enum):
    PENDING = "pending"
    GENERATING_RECIPE = "generating_recipe"
    GENERATING_IMAGES = "generating_images"
    GENERATING_AUDIO = "generating_audio"
    GENERATING_CAPTIONS = "generating_captions"
    ASSEMBLING_VIDEO = "assembling_video"
    PUBLISHING = "publishing"
    COMPLETED = "completed"
    FAILED = "failed"


class PipelineRun(BaseModel):
    id: str
    status: PipelineStatus = PipelineStatus.PENDING
    recipe_id: str | None = None
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: datetime | None = None
    assets: GeneratedAssets | None = None
    publish_results: list[PublishResult] = Field(default_factory=list)
    error: str | None = None
