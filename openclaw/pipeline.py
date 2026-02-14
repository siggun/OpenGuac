"""End-to-end pipeline orchestrator for OpenClaw."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime
from pathlib import Path

from openclaw.assembler.video import VideoAssembler
from openclaw.config import AppConfig, MUSIC_DIR
from openclaw.generators.audio import AudioGenerator
from openclaw.generators.captions import CaptionGenerator
from openclaw.generators.images import ImageGenerator
from openclaw.generators.recipe import RecipeGenerator
from openclaw.models import (
    Cuisine,
    Difficulty,
    GeneratedAssets,
    PipelineRun,
    PipelineStatus,
    PublishResult,
    VideoMetadata,
)
from openclaw.publishers.tiktok import TikTokPublisher
from openclaw.publishers.youtube import YouTubePublisher
from openclaw.utils.prompts import METADATA_GENERATION_PROMPT

logger = logging.getLogger(__name__)


class Pipeline:
    """Orchestrates the full recipe video generation pipeline."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.recipe_gen = RecipeGenerator(config.ollama)
        self.image_gen = ImageGenerator(config.image_gen)
        self.audio_gen = AudioGenerator(config.tts)
        self.caption_gen = CaptionGenerator(config.whisper)
        self.video_assembler = VideoAssembler(config.video)
        self.youtube = YouTubePublisher(config.youtube)
        self.tiktok = TikTokPublisher(config.tiktok)

    def run(
        self,
        cuisine: Cuisine | None = None,
        difficulty: Difficulty | None = None,
        publish: bool = True,
        platforms: list[str] | None = None,
    ) -> PipelineRun:
        """Execute the full pipeline: generate, assemble, and optionally publish.

        Args:
            cuisine: Cuisine type (random if None).
            difficulty: Difficulty level (random if None).
            publish: Whether to publish after assembly.
            platforms: Which platforms to publish to (default: all configured).

        Returns:
            PipelineRun with status and results.
        """
        run_id = uuid.uuid4().hex[:12]
        run = PipelineRun(id=run_id)

        run_dir = self.config.output_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Step 1: Generate recipe
            run.status = PipelineStatus.GENERATING_RECIPE
            logger.info("[%s] Generating recipe...", run_id)
            recipe = self.recipe_gen.generate(cuisine, difficulty, self.config.video.max_duration)
            run.recipe_id = recipe.id

            # Step 2: Generate images
            run.status = PipelineStatus.GENERATING_IMAGES
            logger.info("[%s] Generating images...", run_id)
            images_dir = run_dir / "images"
            images = self.image_gen.generate_recipe_images(recipe, images_dir)

            # Step 3: Generate audio
            run.status = PipelineStatus.GENERATING_AUDIO
            logger.info("[%s] Generating audio...", run_id)
            audio_dir = run_dir / "audio"
            clips = self.audio_gen.generate_recipe_audio(recipe, audio_dir)
            full_audio = self.audio_gen.concatenate_clips(clips, audio_dir / "full.wav")

            # Step 4: Generate captions
            run.status = PipelineStatus.GENERATING_CAPTIONS
            logger.info("[%s] Generating captions...", run_id)
            captions = self.caption_gen.transcribe(full_audio)
            self.caption_gen.generate_srt(captions, run_dir / "captions.srt")

            # Step 5: Assemble video
            run.status = PipelineStatus.ASSEMBLING_VIDEO
            logger.info("[%s] Assembling video...", run_id)
            video_path = run_dir / f"{recipe.id}.mp4"

            # Find background music if available
            bg_music = self._find_bg_music()

            self.video_assembler.assemble(
                recipe=recipe,
                images=images,
                audio_path=full_audio,
                captions=captions,
                output_path=video_path,
                bg_music_path=bg_music,
            )

            # Track assets
            run.assets = GeneratedAssets(
                recipe=recipe,
                images=images,
                audio_clips=clips,
                full_audio=full_audio,
                captions=captions,
                video=video_path,
            )

            # Step 6: Publish
            if publish:
                run.status = PipelineStatus.PUBLISHING
                logger.info("[%s] Publishing...", run_id)
                metadata = self._generate_metadata(recipe)
                run.publish_results = self._publish(video_path, metadata, platforms)

            run.status = PipelineStatus.COMPLETED
            run.completed_at = datetime.now()
            logger.info("[%s] Pipeline completed successfully!", run_id)

        except Exception as e:
            run.status = PipelineStatus.FAILED
            run.error = str(e)
            logger.error("[%s] Pipeline failed: %s", run_id, e, exc_info=True)

        return run

    def _generate_metadata(self, recipe) -> VideoMetadata:
        """Generate video metadata for publishing."""
        hashtags = [
            "recipe", "cooking", "food", "foodtok", "cookingvideo",
            recipe.cuisine.value, "homecooking", "easyrecipe",
            "foodie", "delicious", "yummy", "viral", "fyp",
        ] + recipe.tags[:7]

        return VideoMetadata(
            title=f"{recipe.title} | Easy {recipe.cuisine.value.title()} Recipe",
            description=(
                f"{recipe.hook}\n\n"
                f"Learn how to make {recipe.title} in under {recipe.total_time_minutes} minutes!\n"
                f"{recipe.outro}"
            ),
            hashtags=hashtags,
            tags=[recipe.cuisine.value, "recipe", "cooking", "shorts", "food"]
            + recipe.tags[:10],
        )

    def _publish(
        self, video_path: Path, metadata: VideoMetadata, platforms: list[str] | None
    ) -> list[PublishResult]:
        """Publish video to specified platforms."""
        results: list[PublishResult] = []
        target_platforms = platforms or ["youtube", "tiktok"]

        if "youtube" in target_platforms:
            result = self.youtube.upload(video_path, metadata)
            results.append(result)
            if result.success:
                logger.info("Published to YouTube: %s", result.url)
            else:
                logger.warning("YouTube publish failed: %s", result.error)

        if "tiktok" in target_platforms:
            result = self.tiktok.upload(video_path, metadata)
            results.append(result)
            if result.success:
                logger.info("Published to TikTok: %s", result.video_id)
            else:
                logger.warning("TikTok publish failed: %s", result.error)

        return results

    def _find_bg_music(self) -> Path | None:
        """Find a background music file from the music directory."""
        if not MUSIC_DIR.exists():
            return None
        music_files = list(MUSIC_DIR.glob("*.mp3")) + list(MUSIC_DIR.glob("*.wav"))
        if not music_files:
            return None
        import random
        return random.choice(music_files)
