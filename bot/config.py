from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    slack_bot_token: str
    slack_channel_id: str
    schedule_url: str
    accepted_url: str
    site_url: str
    lead_minutes: int
    poll_interval_sec: int
    state_file: Path
    dry_run: bool
    poster_day1_channel_id: str | None
    poster_day2_channel_id: str | None
    poster_day3_channel_id: str | None

    @classmethod
    def from_env(cls) -> Config:
        site_url = _require("PPL_SITE_URL")
        return cls(
            slack_bot_token=_require("SLACK_BOT_TOKEN"),
            slack_channel_id=_require("SLACK_CHANNEL_ID"),
            schedule_url=_require("PPL_SCHEDULE_URL"),
            accepted_url=os.getenv(
                "PPL_ACCEPTED_URL",
                site_url.rstrip("/") + "/api/accepted.json",
            ),
            site_url=site_url,
            lead_minutes=int(os.getenv("LEAD_MINUTES", "5")),
            poll_interval_sec=int(os.getenv("POLL_INTERVAL_SEC", "60")),
            state_file=Path(os.getenv("STATE_FILE", "./notified.json")),
            dry_run=os.getenv("DRY_RUN", "0") == "1",
            poster_day1_channel_id=os.getenv("SLACK_POSTER_DAY1_CHANNEL_ID"),
            poster_day2_channel_id=os.getenv("SLACK_POSTER_DAY2_CHANNEL_ID"),
            poster_day3_channel_id=os.getenv("SLACK_POSTER_DAY3_CHANNEL_ID"),
        )

    def poster_channel_for_group(self, group: str) -> str | None:
        mapping = {
            "A": self.poster_day1_channel_id,
            "B": self.poster_day2_channel_id,
            "C": self.poster_day3_channel_id,
        }
        return mapping.get(group)


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value
