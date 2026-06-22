from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    slack_bot_token: str
    slack_channel_id: str
    schedule_url: str
    site_url: str
    lead_minutes: int
    poll_interval_sec: int
    state_file: Path
    dry_run: bool

    @classmethod
    def from_env(cls) -> Config:
        return cls(
            slack_bot_token=_require("SLACK_BOT_TOKEN"),
            slack_channel_id=_require("SLACK_CHANNEL_ID"),
            schedule_url=_require("PPL_SCHEDULE_URL"),
            site_url=_require("PPL_SITE_URL"),
            lead_minutes=int(os.getenv("LEAD_MINUTES", "5")),
            poll_interval_sec=int(os.getenv("POLL_INTERVAL_SEC", "60")),
            state_file=Path(os.getenv("STATE_FILE", "./notified.json")),
            dry_run=os.getenv("DRY_RUN", "0") == "1",
        )


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value
