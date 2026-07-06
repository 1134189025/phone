from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    password: str = Field(min_length=1)


class ImportRequest(BaseModel):
    text: str


class AvailabilityRequest(BaseModel):
    available: bool
