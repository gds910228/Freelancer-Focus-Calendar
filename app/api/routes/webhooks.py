from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, HttpUrl
from sqlmodel import Session, select

from app.infra.db import get_session
from app.models.webhook import Webhook

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


class WebhookCreate(BaseModel):
    url: HttpUrl = Field(description="Callback URL (http/https)")
    secret: Optional[str] = Field(default=None, max_length=512)
    active: bool = True


class WebhookRead(BaseModel):
    id: UUID
    url: HttpUrl
    active: bool

    class Config:
        from_attributes = True


@router.post("", response_model=WebhookRead)
def create_webhook(payload: WebhookCreate, session: Session = Depends(get_session)):
    # 基础校验（HttpUrl 已校验 scheme/host）
    hook = Webhook(url=str(payload.url), secret=payload.secret, active=payload.active)
    session.add(hook)
    session.commit()
    session.refresh(hook)
    return hook


@router.get("", response_model=List[WebhookRead])
def list_webhooks(session: Session = Depends(get_session)):
    stmt = select(Webhook).order_by(Webhook.created_at.desc())
    return session.exec(stmt).all()


@router.delete("/{hook_id}", status_code=204)
def delete_webhook(hook_id: UUID, session: Session = Depends(get_session)):
    hook = session.get(Webhook, hook_id)
    if not hook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    session.delete(hook)
    session.commit()
    return None