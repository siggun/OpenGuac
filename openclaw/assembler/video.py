"""Video assembly using MoviePy and FFmpeg."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
from moviepy import (
    AudioFileClip,
    CompositeAudioClip,
    CompositeVideoClip,
    ImageClip,
    TextClip,
    concatenate_videoclips,
)
from PIL import Image

from openclaw.config import VideoConfig
from openclaw.models import CaptionSegment, Recipe

logger = logging.getLogger(__name__)


class VideoAssembler:
    """Assembles recipe videos from images, audio, and captions."""

    def __init__(self, config: VideoConfig) -> None:
        self.config = config

    def assemble(
        self,
        recipe: Recipe,
        images: list[Path],
        audio_path: Path,
        captions: list[CaptionSegment],
        output_path: Path,
        bg_music_path: Path | None = None,
    ) -> Path:
        """Assemble a complete recipe video.

        Args:
            recipe: Recipe data for text overlays.
            images: List of image paths (title, steps, final).
            audio_path: Path to the combined narration audio.
            captions: Caption segments with timing.
            output_path: Where to save the final video.
            bg_music_path: Optional background music track.

        Returns:
            Path to the assembled video file.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        logger.info("Assembling video for: %s", recipe.title)

        # Load narration audio to determine total duration
        narration = AudioFileClip(str(audio_path))
        total_duration = narration.duration

        # Calculate per-image duration
        num_images = len(images)
        image_duration = total_duration / num_images

        # Create image clips with Ken Burns effect
        image_clips = []
        current_time = 0.0
        for img_path in images:
            clip = self._create_image_clip(img_path, image_duration)
            clip = clip.with_start(current_time)
            image_clips.append(clip)
            current_time += image_duration

        # Create caption overlay clips
        caption_clips = self._create_caption_clips(captions, total_duration)

        # Create title overlay for the first few seconds
        title_overlay = self._create_title_overlay(recipe.title, min(3.0, image_duration))

        # Composite all visual layers
        all_clips = image_clips + caption_clips + [title_overlay]
        video = CompositeVideoClip(
            all_clips,
            size=(self.config.width, self.config.height),
        ).with_duration(total_duration)

        # Build audio track
        audio_tracks = [narration]
        if bg_music_path and bg_music_path.exists():
            bg_music = AudioFileClip(str(bg_music_path))
            # Loop bg music if shorter than video
            if bg_music.duration < total_duration:
                loops = int(total_duration / bg_music.duration) + 1
                bg_music = concatenate_videoclips([bg_music] * loops).subclipped(0, total_duration)
            else:
                bg_music = bg_music.subclipped(0, total_duration)
            bg_music = bg_music.with_volume_scaled(self.config.bg_music_volume)
            audio_tracks.append(bg_music)

        final_audio = CompositeAudioClip(audio_tracks)
        video = video.with_audio(final_audio)

        # Export
        logger.info("Rendering video to %s...", output_path)
        video.write_videofile(
            str(output_path),
            fps=self.config.fps,
            codec=self.config.codec,
            audio_codec=self.config.audio_codec,
            bitrate=self.config.bitrate,
            logger=None,
        )

        # Clean up
        narration.close()
        video.close()

        logger.info("Video assembled: %s (%.1fs)", output_path, total_duration)
        return output_path

    def _create_image_clip(self, image_path: Path, duration: float) -> ImageClip:
        """Create an image clip with Ken Burns (slow zoom) effect."""
        # Resize image to video dimensions
        img = Image.open(image_path)
        img = img.resize((self.config.width, self.config.height), Image.LANCZOS)
        img_array = np.array(img)

        clip = ImageClip(img_array).with_duration(duration)

        # Ken Burns: slow zoom from 100% to 110%
        zoom_start = 1.0
        zoom_end = 1.1

        def zoom_effect(get_frame, t):
            frame = get_frame(t)
            progress = t / duration
            zoom = zoom_start + (zoom_end - zoom_start) * progress

            h, w = frame.shape[:2]
            new_h, new_w = int(h * zoom), int(w * zoom)

            # Resize using PIL for quality
            pil_img = Image.fromarray(frame)
            pil_img = pil_img.resize((new_w, new_h), Image.LANCZOS)

            # Crop back to original size (center crop)
            left = (new_w - w) // 2
            top = (new_h - h) // 2
            pil_img = pil_img.crop((left, top, left + w, top + h))

            return np.array(pil_img)

        clip = clip.transform(zoom_effect)
        return clip

    def _create_caption_clips(
        self, captions: list[CaptionSegment], total_duration: float
    ) -> list[TextClip]:
        """Create animated caption text clips from segments."""
        clips = []

        for segment in captions:
            if not segment.text:
                continue

            # Split long captions into chunks of ~4 words for readability
            words = segment.text.split()
            chunk_size = 4
            chunks = [words[i : i + chunk_size] for i in range(0, len(words), chunk_size)]
            chunk_duration = (segment.end - segment.start) / max(len(chunks), 1)

            for i, chunk in enumerate(chunks):
                text = " ".join(chunk)
                start_time = segment.start + i * chunk_duration
                clip_duration = min(chunk_duration, total_duration - start_time)

                if clip_duration <= 0:
                    break

                txt_clip = TextClip(
                    text=text,
                    font_size=self.config.caption_font_size,
                    color=self.config.caption_color,
                    stroke_color=self.config.caption_stroke_color,
                    stroke_width=self.config.caption_stroke_width,
                    font="Arial-Bold",
                    method="caption",
                    size=(self.config.width - 100, None),
                    text_align="center",
                )

                # Position captions in lower third
                txt_clip = (
                    txt_clip.with_position(("center", self.config.height * 0.75))
                    .with_start(start_time)
                    .with_duration(clip_duration)
                )

                clips.append(txt_clip)

        return clips

    def _create_title_overlay(self, title: str, duration: float) -> TextClip:
        """Create a title text overlay for the opening."""
        txt_clip = TextClip(
            text=title,
            font_size=self.config.caption_font_size + 20,
            color="white",
            stroke_color="black",
            stroke_width=4,
            font="Arial-Bold",
            method="caption",
            size=(self.config.width - 120, None),
            text_align="center",
        )

        txt_clip = (
            txt_clip.with_position(("center", "center"))
            .with_start(0)
            .with_duration(duration)
        )

        return txt_clip
