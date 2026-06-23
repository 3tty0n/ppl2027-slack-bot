from __future__ import annotations

import logging
import time
from datetime import datetime

from bot.accepted import fetch_accepted
from bot.config import Config
from bot.format import format_reminder
from bot.notifier import NotifierState, due_items, item_key
from bot.posters import post_due_posters
from bot.schedule import fetch_schedule
from bot.slack_client import post_message

log = logging.getLogger(__name__)


def run_once(config: Config, state: NotifierState) -> None:
    schedule = fetch_schedule(config.schedule_url)
    accepted = fetch_accepted(config.accepted_url)
    now = datetime.now(schedule.timezone)
    for item in due_items(schedule, now, lead_minutes=config.lead_minutes, state=state):
        text = format_reminder(item, site_url=config.site_url, lead_minutes=config.lead_minutes)
        if config.dry_run:
            log.info("DRY_RUN reminder:\n%s", text)
        else:
            post_message(config.slack_bot_token, config.slack_channel_id, text)
        state.mark_notified(item_key(item))
        post_due_posters(config, accepted, item, state)
        state.save()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = Config.from_env()
    state = NotifierState(config.state_file)
    log.info("Starting PPL schedule reminder bot (lead=%sm, dry_run=%s)", config.lead_minutes, config.dry_run)
    while True:
        try:
            run_once(config, state)
        except Exception:
            log.exception("Reminder loop failed")
        time.sleep(config.poll_interval_sec)


if __name__ == "__main__":
    main()
