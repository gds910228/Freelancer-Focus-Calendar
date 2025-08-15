import asyncio
import hashlib
import hmac
import json
import os
from datetime import datetime, timedelta, timezone
from typing import Optional, Sequence

import httpx
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlmodel import Session, select
from zoneinfo import ZoneInfo

from app.infra.db import ENGINE
from app.models.event import Event
from app.models.webhook import Webhook


# 默认设置
TZ_DEFAULT = os.getenv("TZ", "Asia/Shanghai")
REMIND_DELTA = timedelta(minutes=15)  # 默认提前 15 分钟
RETRY_SCHEDULE = [60, 300, 900, 3600]  # 秒：1m / 5m / 15m / 60m

_scheduler: Optional[AsyncIOScheduler] = None


def _safe_tz(tz_name: Optional[str]) -> ZoneInfo:
    name = tz_name or TZ_DEFAULT
    try:
        return ZoneInfo(name)
    except Exception:
        return ZoneInfo("Asia/Shanghai")


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _local_naive_now(tz_name: Optional[str] = None) -> datetime:
    tz = _safe_tz(tz_name)
    return datetime.now(tz).replace(tzinfo=None)


def _event_reminder_time_local_naive(ev: Event, tz_name: Optional[str] = None) -> Optional[datetime]:
    """
    计算事件的提醒触发时间（本地时区 naive 时间）。
    规则：start_time - 15min；若 start_time 缺失则不提醒。
    """
    if ev.start_time is None:
        return None

    # 事件时间可能是 naive（视为本地时间语义）或 aware（含 tz）
    if ev.start_time.tzinfo is None:
        st_local = ev.start_time
    else:
        # 转换到目标时区后去掉 tz 成为本地语义
        st_local = ev.start_time.astimezone(_safe_tz(tz_name)).replace(tzinfo=None)

    return st_local - REMIND_DELTA


def _sign_body_hmac_sha256_hex(body: bytes, secret: Optional[str]) -> Optional[str]:
    if not secret:
        return None
    mac = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return mac


async def _post_with_retry(url: str, headers: dict, body: bytes, retries: Sequence[int]) -> bool:
    """
    带重试的 POST。retries 为秒数列表，如 [60,300,900,3600]
    成功返回 True；全部失败返回 False。
    """
    timeout = httpx.Timeout(10.0, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        # 首次尝试
        try:
            resp = await client.post(url, headers=headers, content=body)
            if 200 <= resp.status_code < 300:
                return True
        except Exception:
            pass

        # 退避重试
        for sec in retries:
            try:
                await asyncio.sleep(sec)
                resp = await client.post(url, headers=headers, content=body)
                if 200 <= resp.status_code < 300:
                    return True
            except Exception:
                continue

    return False


async def _send_reminders_for_event(event_id: str) -> None:
    """
    任务函数：对单个事件，将通知发送到所有激活的 webhook。
    """
    # 独立会话，确保在 Scheduler Job 中可用
    with Session(ENGINE) as session:
        ev = session.get(Event, event_id)
        if not ev:
            return

        # 组装回调体
        trigger_time = _now_utc().isoformat()
        body_dict = {
            "event_id": str(ev.id),
            "title": ev.title,
            "start_time": ev.start_time.isoformat() if ev.start_time else None,
            "end_time": ev.end_time.isoformat() if ev.end_time else None,
            "description": ev.description,
            "client_name": ev.client_name,
            "tags": ev.tags or [],
            "trigger_time": trigger_time,
        }
        body_bytes = json.dumps(body_dict, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

        # 拉取所有激活的 webhook
        w_stmt = select(Webhook).where(Webhook.active == True)  # noqa: E712
        hooks = session.exec(w_stmt).all()

    # 逐个 webhook 发送（不阻塞主循环：并发发送）
    async def send_one(hook: Webhook):
        headers = {"Content-Type": "application/json"}
        sig = _sign_body_hmac_sha256_hex(body_bytes, hook.secret)
        if sig:
            headers["X-Signature"] = sig
        await _post_with_retry(hook.url, headers, body_bytes, RETRY_SCHEDULE)

    await asyncio.gather(*(send_one(h) for h in hooks))


def schedule_event_reminder(ev: Event, tz_name: Optional[str] = None) -> None:
    """
    为单个事件安排提醒任务（若提醒时间已过或无 start_time 则跳过）。
    """
    if _scheduler is None:
        return

    rt_local = _event_reminder_time_local_naive(ev, tz_name)
    if rt_local is None:
        return

    # 若提醒时间已过，跳过
    now_local = _local_naive_now(tz_name)
    if rt_local <= now_local:
        return

    # APScheduler 默认使用本地时区，可传入 run_date 为 naive 时间
    _scheduler.add_job(
        _send_reminders_for_event,
        "date",
        run_date=rt_local,
        args=[str(ev.id)],
        id=f"reminder:{ev.id}",
        replace_existing=True,
        misfire_grace_time=60,  # 容忍 60s 误触发窗口
    )


def schedule_all_future_reminders(tz_name: Optional[str] = None) -> int:
    """
    为所有未来事件安排提醒，返回已安排的任务数量。
    """
    if _scheduler is None:
        return 0

    now_local = _local_naive_now(tz_name)
    count = 0
    with Session(ENGINE) as session:
        stmt = select(Event).where(Event.start_time >= now_local)
        future_events = session.exec(stmt).all()
        for ev in future_events:
            rt_local = _event_reminder_time_local_naive(ev, tz_name)
            if rt_local and rt_local > now_local:
                _scheduler.add_job(
                    _send_reminders_for_event,
                    "date",
                    run_date=rt_local,
                    args=[str(ev.id)],
                    id=f"reminder:{ev.id}",
                    replace_existing=True,
                    misfire_grace_time=60,
                )
                count += 1
    return count


def start_scheduler_and_load(tz_name: Optional[str] = None) -> None:
    """
    启动全局调度器并为未来事件安排提醒。
    """
    global _scheduler
    if _scheduler is None:
        _scheduler = AsyncIOScheduler()
        _scheduler.start()

    # 启动时加载一次（可视需要定期刷新）
    schedule_all_future_reminders(tz_name)


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler:
        try:
            _scheduler.shutdown(wait=False)
        except Exception:
            pass
        _scheduler = None