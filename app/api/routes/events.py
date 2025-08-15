from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from app.infra.db import get_session
from app.models.event import Event
from app.schemas.event import EventCreate, EventRead, EventUpdate

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventRead)
def create_event(payload: EventCreate, session: Session = Depends(get_session)):
    # end_time 校验
    if payload.end_time and payload.end_time < payload.start_time:
        raise HTTPException(status_code=400, detail="end_time must be >= start_time")

    event = Event(
        title=payload.title,
        start_time=payload.start_time,
        end_time=payload.end_time,
        description=payload.description,
        client_name=payload.client_name,
        tags=payload.tags,
        source="local",
    )
    session.add(event)
    session.commit()
    session.refresh(event)
    return event


@router.get("/{event_id}", response_model=EventRead)
def get_event(event_id: UUID, session: Session = Depends(get_session)):
    event = session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@router.patch("/{event_id}", response_model=EventRead)
def update_event(event_id: UUID, payload: EventUpdate, session: Session = Depends(get_session)):
    event = session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    data = payload.model_dump(exclude_unset=True)

    # 合理性校验：更新后 end_time 不能早于 start_time
    if "start_time" in data and "end_time" in data:
        st = data["start_time"]
        et = data["end_time"]
        if st is not None and et is not None and et < st:
            raise HTTPException(status_code=400, detail="end_time must be >= start_time")
    elif "end_time" in data and data["end_time"] is not None:
        st = data.get("start_time", event.start_time)
        if data["end_time"] < st:
            raise HTTPException(status_code=400, detail="end_time must be >= start_time")

    for k, v in data.items():
        setattr(event, k, v)

    event.updated_at = datetime.now(timezone.utc)
    session.add(event)
    session.commit()
    session.refresh(event)
    return event


@router.delete("/{event_id}", status_code=204)
def delete_event(event_id: UUID, session: Session = Depends(get_session)):
    event = session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    session.delete(event)
    session.commit()
    return None


@router.get("", response_model=List[EventRead])
def list_events(
    session: Session = Depends(get_session),
    start: Optional[datetime] = Query(default=None, description="ISO start time (inclusive)"),
    end: Optional[datetime] = Query(default=None, description="ISO end time (inclusive)"),
    client_name: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None, description="keyword in title/description/client"),
    tags: Optional[str] = Query(default=None, description="comma separated tags"),
):
    stmt = select(Event)

    # 时间重叠过滤
    if start and end:
        stmt = stmt.where(
            Event.start_time <= end,
            (Event.end_time.is_(None)) | (Event.end_time >= start),
        )
    elif start:
        stmt = stmt.where((Event.end_time.is_(None)) | (Event.end_time >= start))
    elif end:
        stmt = stmt.where(Event.start_time <= end)

    if client_name:
        stmt = stmt.where(Event.client_name == client_name)

    results = session.exec(stmt).all()

    # 在 Python 层做关键词与标签过滤（兼容 SQLite 的 JSON 列）
    if q:
        q_lower = q.lower()
        results = [
            e
            for e in results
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

            results = [e for e in results if has_all_tags(e)]

    return results