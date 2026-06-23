from __future__ import annotations

from bot.accepted import AcceptedPaper
from bot.schedule import ScheduleItem


def _time_label(item: ScheduleItem) -> str:
    return item.start.strftime("%H:%M")


def format_reminder(item: ScheduleItem, *, site_url: str, lead_minutes: int) -> str:
    base = site_url.rstrip("/") + "/"
    lines = [
        f"🔔 {lead_minutes}分後（{_time_label(item)}）: {item.title}",
    ]
    if item.chair:
        lines.append(f"座長: {item.chair}")

    if item.kind == "poster_session" and item.group:
        lines.append(f"プログラム: {base}program.html#pgroup-{item.group}")
    elif item.presentations:
        for talk in item.presentations:
            if talk.get("withdrawn"):
                continue
            title = talk.get("title", "")
            category = talk.get("category", "")
            presenter = talk.get("presenter", "")
            lines.append(f"• [{category}] {title} — {presenter}")

    return "\n".join(lines)


def format_poster_paper(paper: AcceptedPaper) -> str:
    authors = ", ".join(author.strip() for author in paper.authors if author.strip())
    lines = [f"[C3] {paper.title}"]
    if authors:
        lines.append(f"著者: {authors}")
    return "\n".join(lines)
