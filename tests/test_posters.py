import json
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from bot.accepted import load_accepted_json
from bot.config import Config
from bot.notifier import NotifierState, poster_key
from bot.posters import post_due_posters
from bot.schedule import ScheduleItem


def _config(tmp_path, *, dry_run: bool = False) -> Config:
    return Config(
        slack_bot_token="xoxb-test",
        slack_channel_id="CMAIN",
        schedule_url="https://example.org/api/schedule.json",
        accepted_url="https://example.org/api/accepted.json",
        site_url="https://example.org/",
        lead_minutes=5,
        poll_interval_sec=60,
        state_file=tmp_path / "notified.json",
        dry_run=dry_run,
        poster_day1_channel_id="CDAY1",
        poster_day2_channel_id="CDAY2",
        poster_day3_channel_id="CDAY3",
    )


def test_post_due_posters_posts_one_message_per_title(tmp_path):
    fixture = Path(__file__).parent / "fixtures" / "accepted.json"
    accepted = load_accepted_json(json.loads(fixture.read_text(encoding="utf-8")))
    tz = ZoneInfo("Asia/Tokyo")
    item = ScheduleItem(
        kind="poster_session",
        start=datetime(2026, 3, 9, 17, 0, tzinfo=tz),
        end=datetime(2026, 3, 9, 18, 0, tzinfo=tz),
        title="セッション4 ポスター・デモ発表 グループA",
        chair="橋本健二",
        group="A",
        presentations=[],
    )
    state = NotifierState(tmp_path / "notified.json")
    config = _config(tmp_path)

    with patch("bot.posters.post_message") as post_message:
        post_due_posters(config, accepted, item, state)

    assert post_message.call_count == 1
    channel, text = post_message.call_args.args[1], post_message.call_args.args[2]
    assert channel == "CDAY1"
    assert "[C3] Poster A1" in text
    assert "著者: Alice, Bob" in text
    assert state.is_notified(poster_key("poster-a1"))


def test_post_due_posters_skips_non_poster_sessions(tmp_path):
    fixture = Path(__file__).parent / "fixtures" / "accepted.json"
    accepted = load_accepted_json(json.loads(fixture.read_text(encoding="utf-8")))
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
    state = NotifierState(tmp_path / "notified.json")
    config = _config(tmp_path)

    with patch("bot.posters.post_message") as post_message:
        post_due_posters(config, accepted, item, state)

    post_message.assert_not_called()
