from __future__ import annotations

import logging

from bot.accepted import AcceptedPapers, c3_papers_for_group
from bot.config import Config
from bot.format import format_poster_paper
from bot.notifier import NotifierState, poster_key
from bot.schedule import ScheduleItem
from bot.slack_client import post_message

log = logging.getLogger(__name__)


def post_due_posters(
    config: Config,
    accepted: AcceptedPapers,
    item: ScheduleItem,
    state: NotifierState,
) -> None:
    if item.kind != "poster_session" or not item.group:
        return

    channel_id = config.poster_channel_for_group(item.group)
    if not channel_id:
        log.warning("No poster channel configured for group %s; skipping poster posts", item.group)
        return

    papers = c3_papers_for_group(accepted, item.group)
    for paper in papers:
        key = poster_key(paper.id)
        if state.is_notified(key):
            continue
        text = format_poster_paper(paper)
        if config.dry_run:
            log.info("DRY_RUN poster (%s):\n%s", channel_id, text)
        else:
            post_message(config.slack_bot_token, channel_id, text)
        state.mark_notified(key)
