from datetime import datetime, timezone
import uuid
from typing import List, Optional

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


class Event(SQLModel, table=True):
    """
    事件模型（MVP）
    - id: 主键 UUID
    - title: 标题（1~200）
    - start_time / end_time: 开始/结束时间（建议使用带时区的 ISO8601，内部统一按 UTC 处理）
    - description: 描述（可选）
    - client_name: 客户名称（可选）
    - tags: 标签（字符串数组，JSON 存储）
    - source: 事件来源（local | google）
    - source_ext_id: 第三方外部事件 ID（用于双向同步）
    - created_at / updated_at: 创建/更新时间（UTC）
    """
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, index=True)
    title: str = Field(min_length=1, max_length=200)
    start_time: datetime
    end_time: Optional[datetime] = None
    description: Optional[str] = Field(default=None, max_length=2000)
    client_name: Optional[str] = Field(default=None, max_length=200)
    tags: Optional[List[str]] = Field(default=None, sa_column=Column(JSON))

    source: str = Field(default="local", max_length=50)
    source_ext_id: Optional[str] = Field(default=None, max_length=200)

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))