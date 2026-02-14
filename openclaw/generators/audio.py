"""Text-to-speech narration using Coqui TTS."""

from __future__ import annotations

import logging
import wave
from pathlib import Path

import numpy as np

from openclaw.config import TTSConfig
from openclaw.models import Recipe

logger = logging.getLogger(__name__)


class AudioGenerator:
    """Generates voiceover narration using Coqui TTS."""

    def __init__(self, config: TTSConfig) -> None:
        self.config = config
        self._tts = None

    @property
    def tts(self):
        """Lazy-load the TTS model."""
        if self._tts is None:
            logger.info("Loading TTS model: %s", self.config.model_name)
            from TTS.api import TTS

            self._tts = TTS(model_name=self.config.model_name)
            logger.info("TTS model loaded")
        return self._tts

    def generate_clip(self, text: str, output_path: Path) -> Path:
        """Generate a single audio clip from text.

        Args:
            text: Text to convert to speech.
            output_path: Where to save the WAV file.

        Returns:
            Path to the saved audio file.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)

        logger.info("Generating audio: %s", text[:60])
        self.tts.tts_to_file(
            text=text,
            file_path=str(output_path),
            speed=self.config.speed,
        )

        logger.info("Saved audio to %s", output_path)
        return output_path

    def generate_recipe_audio(self, recipe: Recipe, output_dir: Path) -> list[Path]:
        """Generate all audio clips for a recipe video.

        Generates clips for:
        - Hook (opening line)
        - Each step's voiceover
        - Outro (closing line)

        Args:
            recipe: The recipe to narrate.
            output_dir: Directory to save audio files.

        Returns:
            List of paths to audio clips, in order.
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        clips: list[Path] = []

        # Hook
        hook_path = output_dir / "00_hook.wav"
        self.generate_clip(recipe.hook, hook_path)
        clips.append(hook_path)

        # Step voiceovers
        for step in recipe.steps:
            step_path = output_dir / f"{step.order:02d}_step.wav"
            self.generate_clip(step.voiceover, step_path)
            clips.append(step_path)

        # Outro
        outro_path = output_dir / "99_outro.wav"
        self.generate_clip(recipe.outro, outro_path)
        clips.append(outro_path)

        logger.info("Generated %d audio clips for recipe: %s", len(clips), recipe.title)
        return clips

    def concatenate_clips(self, clips: list[Path], output_path: Path, gap_seconds: float = 0.3) -> Path:
        """Concatenate multiple WAV clips into a single audio file.

        Args:
            clips: List of WAV file paths to concatenate.
            output_path: Where to save the combined audio.
            gap_seconds: Silence gap between clips in seconds.

        Returns:
            Path to the combined audio file.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Read all clips
        audio_data = []
        sample_rate = None
        sample_width = None
        n_channels = None

        for clip_path in clips:
            with wave.open(str(clip_path), "rb") as wf:
                if sample_rate is None:
                    sample_rate = wf.getframerate()
                    sample_width = wf.getsampwidth()
                    n_channels = wf.getnchannels()

                frames = wf.readframes(wf.getnframes())
                audio_data.append(np.frombuffer(frames, dtype=np.int16))

        # Create silence gap
        gap_samples = int(sample_rate * gap_seconds)
        silence = np.zeros(gap_samples * n_channels, dtype=np.int16)

        # Concatenate with gaps
        combined = []
        for i, data in enumerate(audio_data):
            combined.append(data)
            if i < len(audio_data) - 1:
                combined.append(silence)

        combined_audio = np.concatenate(combined)

        # Write output
        with wave.open(str(output_path), "wb") as wf:
            wf.setnchannels(n_channels)
            wf.setsampwidth(sample_width)
            wf.setframerate(sample_rate)
            wf.writeframes(combined_audio.tobytes())

        logger.info("Combined %d clips into %s", len(clips), output_path)
        return output_path
