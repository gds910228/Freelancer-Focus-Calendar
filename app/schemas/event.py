from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class EventBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    start_time: datetime
    end_time: Optional[datetime] = None
    description: Optional[str] = Field(default=None, max_length=2000)
    client_name: Optional[str] = Field(default=None, max_length=200)
    tags: Optional[List[str]] = None

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, v):
        if v is None:
            return v
        # 去重并保持顺序
        seen = set()
        norm = []
        for t in v:
            if not isinstance(t, str):
                continue
            t2 = t.strip()
            if t2 and t2 not in seen:
                seen.add(t2)
                norm.append(t2)
        return norm


class EventCreate(EventBase):
    pass


class EventUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    description: Optional[str] = Field(default=None, max_length=2000)
    client_name: Optional[str] = Field(default=None, max_length=200)
    tags: Optional[List[str]] = None

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, v):
        if v is None:
            return v
        seen = set()
        norm = []
        for t in v:
            if not isinstance(t, str):
                continue
            t2 = t.strip()
            if t2 and t2 not in seen:
                seen.add(t2)
                norm.append(t2)
        return norm


class EventRead(EventBase):
    id: UUID
    source: str
    source_ext_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime