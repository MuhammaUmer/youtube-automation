"""Official YouTube Data API v3 uploader.

Resumable upload, publishAt scheduling, duplicate guard (uploaded IDs
saved to disk BEFORE verification), hard stop on uploadLimitExceeded /
429 rate limit. OAuth token file is YOURS: created by your own consent
in your own Google Cloud project. Never share it, never commit it.
"""
from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path

from .config import Config
from .models import VideoPackage

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.readonly"]
# Title/publishAt edits later need the broader scope; add before re-consent:
# "https://www.googleapis.com/auth/youtube.force-ssl"


class RateLimitStop(RuntimeError):
    """Upload limit hit: stop the batch, retry after reset (~24h)."""


class YouTubeUploader:
    def __init__(self, config: Config):
        self.config = config
        self._service = None
        self.state_file = Path(config.data_dir) / "uploaded-ids.json"

    # -- auth ---------------------------------------------------------
    def service(self):
        if self._service is not None:
            return self._service
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        token = Path(self.config.token_file)
        if not token.exists():
            raise FileNotFoundError(
                f"No OAuth token at {token}. Run the one-time consent in "
                "README step 3 with YOUR OWN Google account/channel.")
        creds = Credentials.from_authorized_user_file(str(token), SCOPES)
        self._service = build("youtube", "v3", credentials=creds)
        return self._service

    def channel_id(self) -> str:
        resp = self.service().channels().list(part="id,snippet", mine=True).execute()
        items = resp.get("items", [])
        if not items:
            raise RuntimeError("token has no channel, wrong account selected?")
        return items[0]["id"]

    # -- duplicate guard ----------------------------------------------
    def _load_state(self) -> dict:
        if self.state_file.exists():
            return json.loads(self.state_file.read_text())
        return {}

    def _save_state(self, state: dict) -> None:
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps(state, indent=2))

    # -- upload ---------------------------------------------------------
    def upload(self, pkg: VideoPackage, publish_at: datetime | None = None) -> str:
        state = self._load_state()
        key = f"{pkg.title}|{pkg.file_path}"
        if key in state:
            return state[key]  # duplicate guard: already uploaded
        from googleapiclient.http import MediaFileUpload
        status = {"privacyStatus": "private" if publish_at else "public",
                  "selfDeclaredMadeForKids": False}
        if publish_at:
            status["publishAt"] = publish_at.astimezone(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ")
        body = {"snippet": {"title": pkg.title, "description": pkg.description,
                            "tags": pkg.tags, "categoryId": "27",  # Education
                            "defaultLanguage": "en"},
                "status": status}
        media = MediaFileUpload(pkg.file_path, resumable=True,
                                mimetype="video/mp4")
        try:
            req = self.service().videos().insert(
                part="snippet,status", body=body, media_body=media)
            resp = None
            while resp is None:
                _, resp = req.next_chunk()
        except Exception as e:  # classify limit errors, stop hard
            msg = str(e)
            if "uploadLimitExceeded" in msg or "429" in msg or "quota" in msg.lower():
                raise RateLimitStop(
                    "YouTube upload/rate limit hit. Stop batch, retry after "
                    f"reset. Original: {msg[:200]}") from e
            raise
        video_id = resp["id"]
        state[key] = video_id
        self._save_state(state)  # save ID immediately, before verification
        if pkg.thumbnail_path:
            self.set_thumbnail(video_id, pkg.thumbnail_path)
        return video_id

    def set_thumbnail(self, video_id: str, image_path: str) -> None:
        from googleapiclient.http import MediaFileUpload
        try:
            self.service().thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(image_path)).execute()
        except Exception as e:
            if "429" in str(e):
                raise RateLimitStop("thumbnail rate limit, retry later") from e
            raise
