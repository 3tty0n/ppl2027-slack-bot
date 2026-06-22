from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx


@dataclass(frozen=True)
class ScheduleItem:
    kind: str
    start: datetime
    end: datetime
    title: str
    chair: str | None
    group: str | None
    presentations: list[dict]


@dataclass(frozen=True)
class Schedule:
    timezone: ZoneInfo
    items: list[ScheduleItem]


def load_schedule_json(data: dict) -> Schedule:
    tz = ZoneInfo(data["conference"]["timezone"])
    items: list[ScheduleItem] = []
    for raw in data["items"]:
        items.append(
            ScheduleItem(
                kind=raw["kind"],
                start=datetime.fromisoformat(raw["start"]),
                end=datetime.fromisoformat(raw["end"]),
                title=raw["title"],
                chair=raw.get("chair"),
                group=raw.get("group"),
                presentations=list(raw.get("presentations") or []),
            )
        )
    return Schedule(timezone=tz, items=items)


def fetch_schedule(url: str, *, client: httpx.Client | None = None) -> Schedule:
    owns_client = client is None
    client = client or httpx.Client(timeout=10.0)
    try:
        response = client.get(url)
        response.raise_for_status()
        return load_schedule_json(response.json())
    finally:
        if owns_client:
            client.close()
