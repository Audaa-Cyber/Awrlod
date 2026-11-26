"""API request and response schemas."""
from pydantic import BaseModel, ConfigDict, Field


class InspectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    url: str = Field(min_length=1, max_length=2048)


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
