import os
from typing import Generator, Optional

from sqlmodel import SQLModel, Session, create_engine


def _database_url() -> str:
    # 默认使用 SQLite，后续可通过环境变量切换到 Postgres 等
    return os.getenv("DATABASE_URL", "sqlite:///./data.db")


def _is_sqlite(url: str) -> bool:
    return url.startswith("sqlite://")


def build_engine(url: Optional[str] = None):
    url = url or _database_url()
    connect_args = {"check_same_thread": False} if _is_sqlite(url) else {}
    engine = create_engine(url, echo=False, connect_args=connect_args)
    return engine


# 全局 Engine（简单实现，后续可改为延迟初始化或依赖注入）
ENGINE = build_engine()


def init_db() -> None:
    """
    初始化数据库结构。在应用启动时调用：
        from app.infra.db import init_db
        init_db()
    """
    # Ensure models are imported so SQLModel can register tables
    from app.models.event import Event  # noqa: F401
    from app.models.webhook import Webhook  # noqa: F401

    SQLModel.metadata.create_all(ENGINE)


def get_session() -> Generator[Session, None, None]:
    """
    FastAPI 依赖使用方式：
        from fastapi import Depends
        def endpoint(session: Session = Depends(get_session)):
            ...
    """
    with Session(ENGINE) as session:
        yield session