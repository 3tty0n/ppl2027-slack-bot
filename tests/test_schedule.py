from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import json
import pytest

from bot.schedule import load_schedule_json


@pytest.fixture
def fixture_data() -> dict:
    return json.loads(
        (Path(__file__).parent / "fixtures" / "schedule.json").read_text(encoding="utf-8")
    )


def test_load_schedule_json_parses_timezone_and_start(fixture_data):
    schedule = load_schedule_json(fixture_data)
    assert schedule.timezone == ZoneInfo("Asia/Tokyo")
    assert len(schedule.items) >= 1
    first = schedule.items[0]
    assert first.start == datetime(2026, 3, 9, 13, 0, tzinfo=schedule.timezone)
    assert first.title == "オープニング"
