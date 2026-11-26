"""API request and response schemas."""
from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class InspectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    url: str = Field(min_length=1, max_length=2048)


class DownloadRequest(InspectRequest):
    format_id: str = Field(min_length=1, max_length=128)


class DownloadJobResponse(BaseModel):
    job_id: str
    status: str
    created_at: float
    expires_at: float
    attempts: int
    download_url: str | None = None
    file_name: str | None = None
    file_size_bytes: int | None = None
    error_code: str | None = None
    progress_percent: int = 0
    progress_items: list[int] = Field(default_factory=list)


class PlatformResponse(BaseModel):
    id: str
    name: str
    integration_status: str


class PlatformsResponse(BaseModel):
    platforms: list[PlatformResponse]


class InspectResponse(BaseModel):
    platform: str
    platform_name: str
    integration_status: str
    message: str


class MediaFormatResponse(BaseModel):
    format_id: str = Field(min_length=1, max_length=128)
    container: str = Field(min_length=1, max_length=32)
    video_codec: str | None = None
    audio_codec: str | None = None
    width: int | None = Field(default=None, gt=0)
    height: int | None = Field(default=None, gt=0)
    bitrate_kbps: int | None = Field(default=None, gt=0)
    file_size_bytes: int | None = Field(default=None, gt=0)
    has_video: bool
    has_audio: bool


class VideoMetadataResponse(BaseModel):
    platform: str
    source_id: str = Field(min_length=1, max_length=256)
    title: str = Field(min_length=1, max_length=1000)
    thumbnail_url: HttpUrl | None = None
    duration_seconds: int | None = Field(default=None, ge=0)
    creator_name: str | None = Field(default=None, max_length=256)
    thumbnail_width: int | None = Field(default=None, gt=0)
    thumbnail_height: int | None = Field(default=None, gt=0)


class SearchResponse(BaseModel):
    metadata: VideoMetadataResponse
    formats: list[MediaFormatResponse]


class BulkDownloadItem(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    url: str = Field(min_length=1, max_length=2048)
    format_id: str = Field(min_length=1, max_length=128)


class BulkDownloadRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[BulkDownloadItem] = Field(min_length=1, max_length=8)
