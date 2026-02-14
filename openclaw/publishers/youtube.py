"""YouTube Shorts publishing via YouTube Data API v3."""

from __future__ import annotations

import logging
from pathlib import Path

from openclaw.config import YouTubeConfig
from openclaw.models import PublishResult, VideoMetadata

logger = logging.getLogger(__name__)


class YouTubePublisher:
    """Uploads videos to YouTube Shorts using the Data API v3."""

    def __init__(self, config: YouTubeConfig) -> None:
        self.config = config
        self._service = None

    @property
    def service(self):
        """Lazy-load YouTube API service."""
        if self._service is None:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build

            credentials = Credentials(
                token=None,
                refresh_token=self.config.refresh_token,
                client_id=self.config.client_id,
                client_secret=self.config.client_secret,
                token_uri="https://oauth2.googleapis.com/token",
            )

            self._service = build("youtube", "v3", credentials=credentials)
            logger.info("YouTube API service initialized")
        return self._service

    def upload(self, video_path: Path, metadata: VideoMetadata) -> PublishResult:
        """Upload a video to YouTube as a Short.

        Args:
            video_path: Path to the MP4 video file.
            metadata: Video metadata (title, description, tags).

        Returns:
            PublishResult with upload status and video URL.
        """
        if not self.config.client_id or not self.config.refresh_token:
            return PublishResult(
                platform="youtube",
                success=False,
                error="YouTube credentials not configured",
            )

        try:
            from googleapiclient.http import MediaFileUpload

            description = metadata.description
            if metadata.hashtags:
                hashtag_str = " ".join(f"#{h}" for h in metadata.hashtags[:15])
                description = f"{description}\n\n{hashtag_str}"
            # YouTube Shorts require #Shorts in title or description
            if "#Shorts" not in description:
                description += "\n\n#Shorts"

            body = {
                "snippet": {
                    "title": metadata.title[:100],
                    "description": description[:5000],
                    "tags": metadata.tags[:30],
                    "categoryId": self.config.category_id,
                },
                "status": {
                    "privacyStatus": self.config.privacy_status,
                    "selfDeclaredMadeForKids": self.config.made_for_kids,
                },
            }

            media = MediaFileUpload(
                str(video_path),
                mimetype="video/mp4",
                resumable=True,
                chunksize=256 * 1024,
            )

            logger.info("Uploading to YouTube: %s", metadata.title)
            request = self.service.videos().insert(
                part="snippet,status",
                body=body,
                media_body=media,
            )

            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    logger.info("Upload progress: %d%%", int(status.progress() * 100))

            video_id = response["id"]
            url = f"https://youtube.com/shorts/{video_id}"

            logger.info("Uploaded to YouTube: %s", url)
            return PublishResult(
                platform="youtube",
                success=True,
                video_id=video_id,
                url=url,
            )

        except Exception as e:
            logger.error("YouTube upload failed: %s", e)
            return PublishResult(
                platform="youtube",
                success=False,
                error=str(e),
            )

    def validate_credentials(self) -> bool:
        """Check if YouTube credentials are configured and valid."""
        if not self.config.client_id or not self.config.refresh_token:
            return False
        try:
            self.service.channels().list(part="snippet", mine=True).execute()
            return True
        except Exception:
            return False
