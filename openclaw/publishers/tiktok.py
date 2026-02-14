"""TikTok video publishing via TikTok Content Posting API."""

from __future__ import annotations

import logging
import time
from pathlib import Path

import requests

from openclaw.config import TikTokConfig
from openclaw.models import PublishResult, VideoMetadata

logger = logging.getLogger(__name__)

TIKTOK_API_BASE = "https://open.tiktokapis.com/v2"


class TikTokPublisher:
    """Uploads videos to TikTok using the Content Posting API."""

    def __init__(self, config: TikTokConfig) -> None:
        self.config = config

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.config.access_token}",
            "Content-Type": "application/json; charset=UTF-8",
        }

    def upload(self, video_path: Path, metadata: VideoMetadata) -> PublishResult:
        """Upload a video to TikTok.

        Uses the direct post flow:
        1. Initialize upload and get upload URL
        2. Upload video file to the provided URL
        3. Check publish status

        Args:
            video_path: Path to the MP4 video file.
            metadata: Video metadata (title, description, hashtags).

        Returns:
            PublishResult with upload status.
        """
        if not self.config.access_token:
            return PublishResult(
                platform="tiktok",
                success=False,
                error="TikTok credentials not configured",
            )

        try:
            # Step 1: Initialize video upload
            file_size = video_path.stat().st_size
            init_response = self._init_upload(file_size)

            if "error" in init_response:
                return PublishResult(
                    platform="tiktok",
                    success=False,
                    error=init_response["error"].get("message", "Init failed"),
                )

            upload_url = init_response["data"]["upload_url"]
            publish_id = init_response["data"]["publish_id"]

            # Step 2: Upload video file
            self._upload_file(upload_url, video_path)

            # Step 3: Poll for publish status
            result = self._poll_status(publish_id)
            return result

        except Exception as e:
            logger.error("TikTok upload failed: %s", e)
            return PublishResult(
                platform="tiktok",
                success=False,
                error=str(e),
            )

    def _init_upload(self, file_size: int) -> dict:
        """Initialize a video upload with TikTok."""
        url = f"{TIKTOK_API_BASE}/post/publish/video/init/"

        payload = {
            "post_info": {
                "privacy_level": "PUBLIC_TO_EVERYONE",
                "disable_duet": False,
                "disable_comment": False,
                "disable_stitch": False,
            },
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": file_size,
                "chunk_size": file_size,
                "total_chunk_count": 1,
            },
        }

        logger.info("Initializing TikTok upload...")
        response = requests.post(url, json=payload, headers=self._headers(), timeout=30)
        response.raise_for_status()
        return response.json()

    def _upload_file(self, upload_url: str, video_path: Path) -> None:
        """Upload the video file to TikTok's storage."""
        file_size = video_path.stat().st_size

        headers = {
            "Content-Range": f"bytes 0-{file_size - 1}/{file_size}",
            "Content-Type": "video/mp4",
        }

        logger.info("Uploading video to TikTok (%d bytes)...", file_size)
        with open(video_path, "rb") as f:
            response = requests.put(upload_url, data=f, headers=headers, timeout=300)
            response.raise_for_status()

        logger.info("Video file uploaded to TikTok")

    def _poll_status(self, publish_id: str, max_attempts: int = 10) -> PublishResult:
        """Poll TikTok for publish status until complete."""
        url = f"{TIKTOK_API_BASE}/post/publish/status/fetch/"

        for attempt in range(max_attempts):
            response = requests.post(
                url,
                json={"publish_id": publish_id},
                headers=self._headers(),
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()

            status = data.get("data", {}).get("status")
            if status == "PUBLISH_COMPLETE":
                logger.info("TikTok publish complete")
                return PublishResult(
                    platform="tiktok",
                    success=True,
                    video_id=publish_id,
                )
            elif status == "FAILED":
                fail_reason = data.get("data", {}).get("fail_reason", "Unknown")
                return PublishResult(
                    platform="tiktok",
                    success=False,
                    error=f"Publish failed: {fail_reason}",
                )

            logger.info("TikTok publish status: %s (attempt %d)", status, attempt + 1)
            time.sleep(5)

        return PublishResult(
            platform="tiktok",
            success=False,
            error="Publish timed out after polling",
        )

    def validate_credentials(self) -> bool:
        """Check if TikTok credentials are configured."""
        return bool(self.config.access_token)
