"""Caption generation using OpenAI Whisper (local)."""

from __future__ import annotations

import logging
from pathlib import Path

from openclaw.config import WhisperConfig
from openclaw.models import CaptionSegment, CaptionWord

logger = logging.getLogger(__name__)


class CaptionGenerator:
    """Generates word-level captions from audio using Whisper."""

    def __init__(self, config: WhisperConfig) -> None:
        self.config = config
        self._model = None

    @property
    def model(self):
        """Lazy-load Whisper model."""
        if self._model is None:
            logger.info("Loading Whisper model: %s", self.config.model_size)
            import whisper

            self._model = whisper.load_model(self.config.model_size)
            logger.info("Whisper model loaded")
        return self._model

    def transcribe(self, audio_path: Path) -> list[CaptionSegment]:
        """Transcribe audio file and return caption segments with word timestamps.

        Args:
            audio_path: Path to the audio file (WAV or MP3).

        Returns:
            List of CaptionSegment objects with word-level timing.
        """
        logger.info("Transcribing audio: %s", audio_path)

        result = self.model.transcribe(
            str(audio_path),
            language=self.config.language,
            word_timestamps=self.config.word_timestamps,
        )

        segments: list[CaptionSegment] = []
        for segment in result.get("segments", []):
            words: list[CaptionWord] = []
            for word_info in segment.get("words", []):
                words.append(
                    CaptionWord(
                        word=word_info["word"].strip(),
                        start=word_info["start"],
                        end=word_info["end"],
                    )
                )

            segments.append(
                CaptionSegment(
                    text=segment["text"].strip(),
                    start=segment["start"],
                    end=segment["end"],
                    words=words,
                )
            )

        logger.info("Transcribed %d segments from %s", len(segments), audio_path)
        return segments

    def generate_srt(self, segments: list[CaptionSegment], output_path: Path) -> Path:
        """Write caption segments to an SRT subtitle file.

        Args:
            segments: Caption segments to write.
            output_path: Where to save the SRT file.

        Returns:
            Path to the SRT file.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w") as f:
            for i, seg in enumerate(segments, 1):
                start = self._format_srt_time(seg.start)
                end = self._format_srt_time(seg.end)
                f.write(f"{i}\n{start} --> {end}\n{seg.text}\n\n")

        logger.info("Wrote SRT captions to %s", output_path)
        return output_path

    @staticmethod
    def _format_srt_time(seconds: float) -> str:
        """Format seconds to SRT timestamp (HH:MM:SS,mmm)."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
