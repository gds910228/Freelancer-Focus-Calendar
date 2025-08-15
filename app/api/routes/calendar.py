from datetime import date as Date, datetime, time, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from zoneinfo import ZoneInfo

from app.infra.db import get_session
from app.models.event import Event
from app.schemas.event import EventRead

router = APIRouter(prefix="/calendar", tags=["calendar"])


class CalendarResponse(BaseModel):
    view: str = Field(description="day | week | month")
    tz: str
    start: datetime
    end: datetime
    count: int
    events: List[EventRead]


def _safe_tz(tz_name: str) -> ZoneInfo:
    try:
        return ZoneInfo(tz_name)
    except Exception:
        return ZoneInfo("Asia/Shanghai")


def _compute_range(target_date: Date, view: str, tz_name: str) -> tuple[datetime, datetime]:
    tz = _safe_tz(tz_name)
    # 以本地时区计算开始/结束（闭开区间 [start, end) ）
    if view == "day":
        start_local = datetime.combine(target_date, time(0, 0, 0))
        end_local = start_local + timedelta(days=1)
    elif view == "week":
        # 周一为一周起始
        weekday = target_date.weekday()  # Monday=0
        start_local = datetime.combine(target_date - timedelta(days=weekday), time(0, 0, 0))
        end_local = start_local + timedelta(days=7)
    elif view == "month":
        start_local = datetime(target_date.year, target_date.month, 1)
        if target_date.month == 12:
            end_local = datetime(target_date.year + 1, 1, 1)
        else:
            end_local = datetime(target_date.year, target_date.month + 1, 1)
    else:
        raise HTTPException(status_code=400, detail="view must be one of: day, week, month")

    # 返回“本地时间语义”的 naive datetime（与 SQLite 存储的 naive 时间比较）
    # 注意：MVP 阶段将事件时间视为本地时间；后续可统一存储为 UTC 并在此转换。
    return start_local, end_local


def _normalize_to_local_naive(dt: Optional[datetime], tz_name: str) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt
    tz = _safe_tz(tz_name)
    return dt.astimezone(tz).replace(tzinfo=None)


@router.get("", response_model=CalendarResponse)
def get_calendar(
    session: Session = Depends(get_session),
    date: Optional[Date] = Query(default=None, description="YYYY-MM-DD; default: today of tz"),
    view: str = Query(default="week", regex="^(day|week|month)$"),
    tz: str = Query(default="Asia/Shanghai"),
    client_name: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None, description="keyword in title/description/client"),
    tags: Optional[str] = Query(default=None, description="comma separated tags"),
):
    # 1) 解析日期（按 tz 的今天作为默认）
    if date is None:
        now_tz = datetime.now(_safe_tz(tz))
        date = now_tz.date()

    # 2) 计算查询区间（本地时间语义，闭开区间 [start, end)）
    start_local, end_local = _compute_range(date, view, tz)

    # 3) 查询基础数据（先从数据库拉取，再在 Python 层过滤，兼容 SQLite JSON）
    stmt = select(Event)
    if client_name:
        stmt = stmt.where(Event.client_name == client_name)
    rows = session.exec(stmt).all()

    # 4) 归一化事件时间到“本地 naive”后做重叠判断
    def overlaps(ev: Event) -> bool:
        st = _normalize_to_local_naive(ev.start_time, tz)
        et = _normalize_to_local_naive(ev.end_time, tz)
        if st is None:
            return False
        # 区间重叠规则： [st, et or +inf) 与 [start_local, end_local) 有重叠
        if et is None:
            return st < end_local
        return (st < end_local) and (et > start_local)

    filtered = [e for e in rows if overlaps(e)]

    # 5) 关键词与标签过滤
    if q:
        q_lower = q.lower()
        filtered = [
            e
            for e in filtered
            if (q_lower in (e.title or "").lower())
            or (q_lower in (e.description or "").lower())
            or (q_lower in (e.client_name or "").lower())
        ]

    if tags:
        wanted = [t.strip() for t in tags.split(",") if t.strip()]
        if wanted:
            wset = set(wanted)

            def has_all_tags(ev: Event) -> bool:
                return bool(ev.tags) and wset.issubset(set(ev.tags))

            filtered = [e for e in filtered if has_all_tags(e)]

    # 6) 响应（将 SQLModel Event 转为 Pydantic EventRead）
    items: List[EventRead] = [EventRead.model_validate(e, from_attributes=True) for e in filtered]
    return CalendarResponse(
        view=view,
        tz=tz,
        start=start_local,
        end=end_local,
        count=len(items),
        events=items,
    )
