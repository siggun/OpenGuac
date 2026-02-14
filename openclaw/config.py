"""Configuration management for OpenClaw."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = DATA_DIR / "output"
MUSIC_DIR = DATA_DIR / "music"
FONTS_DIR = DATA_DIR / "fonts"


class OllamaConfig(BaseModel):
    host: str = "http://localhost:11434"
    model: str = "llama3"
    temperature: float = 0.8
    timeout: int = 120


class ImageGenConfig(BaseModel):
    model_id: str = "stabilityai/stable-diffusion-xl-base-1.0"
    device: str = "cpu"
    num_inference_steps: int = 30
    guidance_scale: float = 7.5
    width: int = 1080
    height: int = 1920


class TTSConfig(BaseModel):
    model_name: str = "tts_models/en/ljspeech/tacotron2-DDC"
    sample_rate: int = 22050
    speed: float = 1.0


class WhisperConfig(BaseModel):
    model_size: str = "base"
    language: str = "en"
    word_timestamps: bool = True


class VideoConfig(BaseModel):
    width: int = 1080
    height: int = 1920
    fps: int = 30
    max_duration: int = 60
    codec: str = "libx264"
    audio_codec: str = "aac"
    bitrate: str = "8M"
    bg_music_volume: float = 0.15
    transition_duration: float = 0.3
    caption_font_size: int = 60
    caption_color: str = "white"
    caption_stroke_color: str = "black"
    caption_stroke_width: int = 3


class YouTubeConfig(BaseModel):
    client_id: str = ""
    client_secret: str = ""
    refresh_token: str = ""
    category_id: str = "26"  # Howto & Style
    privacy_status: str = "public"
    made_for_kids: bool = False


class TikTokConfig(BaseModel):
    client_key: str = ""
    client_secret: str = ""
    access_token: str = ""


class SchedulerConfig(BaseModel):
    cron_expression: str = "0 9 * * *"
    posts_per_day: int = 1
    enabled: bool = False


class AppConfig(BaseModel):
    ollama: OllamaConfig = Field(default_factory=OllamaConfig)
    image_gen: ImageGenConfig = Field(default_factory=ImageGenConfig)
    tts: TTSConfig = Field(default_factory=TTSConfig)
    whisper: WhisperConfig = Field(default_factory=WhisperConfig)
    video: VideoConfig = Field(default_factory=VideoConfig)
    youtube: YouTubeConfig = Field(default_factory=YouTubeConfig)
    tiktok: TikTokConfig = Field(default_factory=TikTokConfig)
    scheduler: SchedulerConfig = Field(default_factory=SchedulerConfig)
    output_dir: Path = OUTPUT_DIR
    db_path: Path = DATA_DIR / "openclaw.db"


def load_config() -> AppConfig:
    """Load configuration from environment variables and defaults."""
    import os

    from dotenv import load_dotenv

    load_dotenv()

    config = AppConfig()

    # Ollama
    if host := os.getenv("OLLAMA_HOST"):
        config.ollama.host = host
    if model := os.getenv("OLLAMA_MODEL"):
        config.ollama.model = model

    # Image generation
    if model_id := os.getenv("SD_MODEL_ID"):
        config.image_gen.model_id = model_id
    if device := os.getenv("SD_DEVICE"):
        config.image_gen.device = device

    # TTS
    if tts_model := os.getenv("TTS_MODEL"):
        config.tts.model_name = tts_model

    # YouTube
    if v := os.getenv("YOUTUBE_CLIENT_ID"):
        config.youtube.client_id = v
    if v := os.getenv("YOUTUBE_CLIENT_SECRET"):
        config.youtube.client_secret = v
    if v := os.getenv("YOUTUBE_REFRESH_TOKEN"):
        config.youtube.refresh_token = v

    # TikTok
    if v := os.getenv("TIKTOK_CLIENT_KEY"):
        config.tiktok.client_key = v
    if v := os.getenv("TIKTOK_CLIENT_SECRET"):
        config.tiktok.client_secret = v
    if v := os.getenv("TIKTOK_ACCESS_TOKEN"):
        config.tiktok.access_token = v

    # Output
    if v := os.getenv("OUTPUT_DIR"):
        config.output_dir = Path(v)
    if v := os.getenv("VIDEO_WIDTH"):
        config.video.width = int(v)
    if v := os.getenv("VIDEO_HEIGHT"):
        config.video.height = int(v)
    if v := os.getenv("VIDEO_FPS"):
        config.video.fps = int(v)
    if v := os.getenv("MAX_VIDEO_DURATION"):
        config.video.max_duration = int(v)

    # Scheduler
    if v := os.getenv("PUBLISH_SCHEDULE"):
        config.scheduler.cron_expression = v
    if v := os.getenv("POSTS_PER_DAY"):
        config.scheduler.posts_per_day = int(v)

    config.output_dir.mkdir(parents=True, exist_ok=True)

    return config
