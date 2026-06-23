from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from bot.schedule import Schedule, ScheduleItem


def item_key(item: ScheduleItem) -> str:
    return f"{item.start.isoformat()}|{item.title}"


def poster_key(paper_id: str) -> str:
    return f"poster|{paper_id}"


class NotifierState:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._notified: set[str] = set()
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            self._notified = set(data.get("notified", []))

    def is_notified(self, key: str) -> bool:
        return key in self._notified

    def mark_notified(self, key: str) -> None:
        self._notified.add(key)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"notified": sorted(self._notified)}
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def due_items(
    schedule: Schedule,
    now: datetime,
    *,
    lead_minutes: int,
    state: NotifierState,
) -> list[ScheduleItem]:
    lead = timedelta(minutes=lead_minutes)
    due: list[ScheduleItem] = []
    for item in schedule.items:
        key = item_key(item)
        if state.is_notified(key):
            continue
        if item.start - lead <= now < item.start:
            due.append(item)
    return due
