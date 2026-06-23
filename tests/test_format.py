from datetime import datetime
from zoneinfo import ZoneInfo

from bot.format import format_poster_paper, format_reminder
from bot.schedule import ScheduleItem


def test_format_session_lists_presentations():
    tz = ZoneInfo("Asia/Tokyo")
    item = ScheduleItem(
        kind="session",
        start=datetime(2026, 3, 9, 13, 10, tzinfo=tz),
        end=datetime(2026, 3, 9, 13, 55, tzinfo=tz),
        title="セッション1 言語設計",
        chair="松下 祐介",
        group=None,
        presentations=[
            {
                "title": "Paper A",
                "category": "C1",
                "presenter": "Alice",
                "withdrawn": False,
            },
            {
                "title": "Paper B",
                "category": "C2",
                "presenter": "Bob",
                "withdrawn": True,
            },
        ],
    )
    text = format_reminder(item, site_url="https://example.org/", lead_minutes=5)
    assert "5分後" in text
    assert "13:10" in text
    assert "セッション1 言語設計" in text
    assert "松下 祐介" in text
    assert "[C1] Paper A — Alice" in text
    assert "Paper B" not in text


def test_format_poster_session_includes_program_link():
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
    text = format_reminder(item, site_url="https://example.org/", lead_minutes=5)
    assert "https://example.org/program.html#pgroup-A" in text


def test_format_poster_paper_includes_title_and_authors():
    from bot.accepted import AcceptedPaper

    paper = AcceptedPaper(
        id="p1",
        title="Poster Title",
        category="C3",
        authors=["Alice", " Bob"],
        withdrawn=False,
        poster={"number": 1, "style": "both", "group": "A"},
    )
    text = format_poster_paper(paper)
    assert text == "[C3] Poster Title\n著者: Alice, Bob"
