from datetime import datetime, timezone
import uuid
from typing import Optional

from sqlmodel import Field, SQLModel


class Webhook(SQLModel, table=True):
    """
    Webhook 注册表（MVP）
    - id: UUID 主键
    - url: 回调地址（HTTP/HTTPS）
    - secret: 可选密钥，用于 HMAC-SHA256 签名
    - active: 是否启用
    - created_at: 创建时间（UTC）
    """
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, index=True)
    url: str = Field(min_length=8, max_length=2048)
    secret: Optional[str] = Field(default=None, max_length=512)
    active: bool = Field(default=True)

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))