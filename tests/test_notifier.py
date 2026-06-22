from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from bot.notifier import NotifierState, due_items, item_key
from bot.schedule import Schedule, ScheduleItem


def test_item_key_is_stable():
    tz = ZoneInfo("Asia/Tokyo")
    item = ScheduleItem(
        kind="session",
        start=datetime(2026, 3, 9, 13, 10, tzinfo=tz),
        end=datetime(2026, 3, 9, 13, 55, tzinfo=tz),
        title="セッション1",
        chair=None,
        group=None,
        presentations=[],
    )
    assert item_key(item) == "2026-03-09T13:10:00+09:00|セッション1"


def test_due_items_returns_item_five_minutes_before_start(tmp_path):
    tz = ZoneInfo("Asia/Tokyo")
    item = ScheduleItem(
        kind="opening",
        start=datetime(2026, 3, 9, 13, 0, tzinfo=tz),
        end=datetime(2026, 3, 9, 13, 10, tzinfo=tz),
        title="オープニング",
        chair=None,
        group=None,
        presentations=[],
    )
    schedule = Schedule(timezone=tz, items=[item])
    state = NotifierState(tmp_path / "notified.json")
    now = datetime(2026, 3, 9, 12, 55, tzinfo=tz)

    due = due_items(schedule, now, lead_minutes=5, state=state)
    assert due == [item]

    state.mark_notified(item_key(item))
    state.save()
    assert due_items(schedule, now, lead_minutes=5, state=state) == []
