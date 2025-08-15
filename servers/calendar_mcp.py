import asyncio
import json
import os
from typing import Optional, List

import httpx
from mcp.server.fastmcp import FastMCP

API_BASE = os.getenv("CALENDAR_API_BASE", "http://127.0.0.1:8001")
API_KEY = os.getenv("API_KEY")


async def api_request(method: str, path: str, json_body: Optional[dict] = None, params: Optional[dict] = None) -> httpx.Response:
    url = API_BASE.rstrip("/") + path
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["X-API-Key"] = API_KEY
    timeout = httpx.Timeout(10.0, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.request(method, url, headers=headers, json=json_body, params=params)
        return resp


def as_text(data) -> str:
    try:
        if isinstance(data, str):
            return data
        return json.dumps(data, ensure_ascii=False)
    except Exception as e:
        return f"Serialization error: {e}"


mcp = FastMCP("freelancer-calendar")


@mcp.tool()
async def healthz() -> str:
    """
    Check API health.
    """
    resp = await api_request("GET", "/healthz")
    try:
        return as_text(resp.json())
    except Exception:
        return as_text({"status_code": resp.status_code, "text": resp.text})


@mcp.tool()
async def create_event(
    title: str,
    start_time: str,
    end_time: Optional[str] = None,
    description: Optional[str] = None,
    client_name: Optional[str] = None,
    tags: Optional[List[str]] = None,
) -> str:
    """
    Create an event.
    ISO8601 times, e.g. 2025-08-16T10:00:00+08:00
    """
    payload = {
        "title": title,
        "start_time": start_time,
        "end_time": end_time,
        "description": description,
        "client_name": client_name,
        "tags": tags,
    }
    resp = await api_request("POST", "/events", json_body=payload)
    try:
        return as_text(resp.json())
    except Exception:
        return as_text({"status_code": resp.status_code, "text": resp.text})


@mcp.tool()
async def list_events(
    start: Optional[str] = None,
    end: Optional[str] = None,
    client_name: Optional[str] = None,
    q: Optional[str] = None,
    tags: Optional[str] = None,
) -> str:
    """
    List events with optional filters.
    start/end are ISO8601 datetimes; tags is comma-separated string.
    """
    params = {
        "start": start,
        "end": end,
        "client_name": client_name,
        "q": q,
        "tags": tags,
    }
    params = {k: v for k, v in params.items() if v is not None}
    resp = await api_request("GET", "/events", params=params)
    try:
        return as_text(resp.json())
    except Exception:
        return as_text({"status_code": resp.status_code, "text": resp.text})


@mcp.tool()
async def get_calendar(
    date: Optional[str] = None,
    view: str = "week",
    tz: str = "Asia/Shanghai",
    client_name: Optional[str] = None,
    q: Optional[str] = None,
    tags: Optional[str] = None,
) -> str:
    """
    Get calendar view: day|week|month with timezone.
    date format YYYY-MM-DD; tags is comma-separated string.
    """
    params = {
        "date": date,
        "view": view,
        "tz": tz,
        "client_name": client_name,
        "q": q,
        "tags": tags,
    }
    params = {k: v for k, v in params.items() if v is not None}
    resp = await api_request("GET", "/calendar", params=params)
    try:
        return as_text(resp.json())
    except Exception:
        return as_text({"status_code": resp.status_code, "text": resp.text})


@mcp.tool()
async def register_webhook(
    url: str,
    secret: Optional[str] = None,
    active: bool = True,
) -> str:
    """
    Register a webhook endpoint to receive reminders.
    """
    payload = {"url": url, "secret": secret, "active": active}
    resp = await api_request("POST", "/webhooks", json_body=payload)
    try:
        return as_text(resp.json())
    except Exception:
        return as_text({"status_code": resp.status_code, "text": resp.text})


def main():
    mcp.run(transport="sse")


if __name__ == "__main__":
    main()
