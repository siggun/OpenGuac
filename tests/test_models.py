"""Tests for OpenClaw data models."""

from openclaw.models import (
    CaptionSegment,
    CaptionWord,
    Cuisine,
    Difficulty,
    GeneratedAssets,
    Ingredient,
    PipelineRun,
    PipelineStatus,
    Recipe,
    RecipeStep,
    VideoMetadata,
)


def test_recipe_creation():
    recipe = Recipe(
        title="Test Guacamole",
        hook="You won't believe this guac hack!",
        cuisine=Cuisine.MEXICAN,
        difficulty=Difficulty.EASY,
        total_time_minutes=10,
        servings=4,
        ingredients=[
            Ingredient(name="avocado", amount="3", unit="whole", notes="ripe"),
            Ingredient(name="lime", amount="1", unit="whole"),
        ],
        steps=[
            RecipeStep(
                order=1,
                instruction="Mash the avocados",
                duration_seconds=10,
                voiceover="Start by mashing three ripe avocados in a bowl.",
                image_prompt="Overhead shot of avocados being mashed in a stone mortar",
            ),
        ],
        outro="Follow for more easy recipes!",
        tags=["guacamole", "easy", "mexican"],
    )
    assert recipe.title == "Test Guacamole"
    assert recipe.cuisine == Cuisine.MEXICAN
    assert len(recipe.ingredients) == 2
    assert len(recipe.steps) == 1


def test_caption_segment():
    segment = CaptionSegment(
        text="Start by mashing the avocados",
        start=0.0,
        end=3.5,
        words=[
            CaptionWord(word="Start", start=0.0, end=0.5),
            CaptionWord(word="by", start=0.5, end=0.7),
            CaptionWord(word="mashing", start=0.7, end=1.2),
        ],
    )
    assert segment.text == "Start by mashing the avocados"
    assert len(segment.words) == 3


def test_pipeline_run():
    run = PipelineRun(id="test123")
    assert run.status == PipelineStatus.PENDING
    assert run.error is None
    assert run.publish_results == []


def test_video_metadata():
    meta = VideoMetadata(
        title="Amazing Guacamole Recipe",
        description="Learn to make perfect guac!",
        hashtags=["recipe", "guacamole"],
        tags=["cooking", "food"],
    )
    assert len(meta.hashtags) == 2
    assert meta.title == "Amazing Guacamole Recipe"
