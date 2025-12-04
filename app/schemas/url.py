from datetime import datetime

from pydantic import BaseModel, HttpUrl


class URLCreate(BaseModel):
    url: HttpUrl


class URLResponse(BaseModel):
    short_code: str
    short_url: str


class URLStats(BaseModel):
    short_code: str
    original_url: str
    created_at: datetime
    click_count: int

    model_config = {"from_attributes": True}
