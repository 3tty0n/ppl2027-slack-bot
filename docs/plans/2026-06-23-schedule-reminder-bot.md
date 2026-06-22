# PPL 2027 Schedule Reminder Slack Bot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Post to a Slack channel what is about to start, 5 minutes before each event in the conference schedule.

**Architecture:** A long-running Python process in this repository polls `{SITE}/api/schedule.json` once per minute, detects items whose start time is within 5 minutes, formats a message, and posts it via Slack Web API. The website repository remains the single source of truth for schedule data; this bot is a read-only HTTP client.

**Tech Stack:** Python 3.11+, httpx, slack-sdk, pytest, Fly.io (recommended deployment)

## Global Constraints

- Notify **5 minutes** before each schedule item starts (`LEAD_MINUTES=5`).
- Poll interval **60 seconds** by default (`POLL_INTERVAL_SEC=60`).
- Timezone comes from `schedule.json` → `conference.timezone` (expected: `Asia/Tokyo`).
- Do not duplicate notifications for the same event (`{start}|{title}` key persisted to disk).
- v1 scope: scheduled reminders only — no slash commands, no mention replies, no Events API.
- Skip withdrawn presentations (`withdrawn: true`) in message body.
- External dependency: schedule JSON published by [ppl2027 site repo](https://github.com/tomokinakamaru/ppl2027) at `/api/schedule.json`.

---

## Architecture

```mermaid
flowchart LR
  subgraph site [ppl2027 site repo]
    BUILD[python build.py]
    JSON[/api/schedule.json]
    BUILD --> JSON
  end

  subgraph bot [ppl2027-slack-bot]
    MAIN[bot/main.py loop]
    SCHED[bot/schedule.py]
    NOTE[bot/notifier.py]
    FMT[bot/format.py]
    SLACK[bot/slack_client.py]
    MAIN --> SCHED --> NOTE --> FMT --> SLACK
  end

  JSON -->|GET| SCHED
  SLACK -->|chat.postMessage| CH[#ppl channel]
```

## Target Repository Layout

```
ppl2027-slack-bot/
├── pyproject.toml
├── README.md
├── .env.example
├── Dockerfile
├── bot/
│   ├── __init__.py
│   ├── config.py
│   ├── schedule.py
│   ├── notifier.py
│   ├── format.py
│   ├── slack_client.py
│   └── main.py
├── tests/
│   ├── fixtures/schedule.json
│   ├── test_schedule.py
│   ├── test_notifier.py
│   └── test_format.py
└── docs/plans/
    └── 2026-06-23-schedule-reminder-bot.md   ← this file
```

## schedule.json Contract (consumer view)

Source: ppl2027 `dist/api/schedule.json`

```json
{
  "conference": {
    "name": "PPL 2026",
    "year": 2026,
    "timezone": "Asia/Tokyo"
  },
  "generated_at": "2026-03-09T12:00:00+09:00",
  "items": [
    {
      "kind": "session",
      "start": "2026-03-09T13:10:00+09:00",
      "end": "2026-03-09T13:55:00+09:00",
      "title": "セッション1 言語設計",
      "chair": "松下 祐介",
      "group": null,
      "presentations": [
        {
          "id": "paper-id",
          "title": "Paper Title",
          "category": "C1",
          "presenter": "Alice",
          "authors": ["Alice", "Bob"],
          "source": null,
          "withdrawn": false,
          "student": false
        }
      ]
    }
  ]
}
```

`kind` values observed: `opening`, `session`, `break`, `poster_session`, `sponsor_talk`, `closing`.

---

### Task 1: Project Scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `bot/__init__.py`
- Create: `tests/fixtures/schedule.json` (copy from ppl2027 `dist/api/schedule.json`, trim to ~5 items for fast tests)

**Interfaces:**
- Produces: installable package `bot` with no runtime logic yet

- [ ] **Step 1: Create pyproject.toml**

```toml
[project]
name = "ppl2027-slack-bot"
version = "0.1.0"
description = "Slack bot that posts PPL schedule reminders 5 minutes before each event"
requires-python = ">=3.11"
dependencies = [
    "httpx>=0.27",
    "slack-sdk>=3.27",
]

[project.optional-dependencies]
dev = ["pytest>=8.0"]

[project.scripts]
ppl-bot = "bot.main:main"

[tool.pytest.ini_options]
testpaths = ["tests"]

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["."]
include = ["bot*"]
```

- [ ] **Step 2: Create .env.example**

```bash
SLACK_BOT_TOKEN=xoxb-your-token
SLACK_CHANNEL_ID=C0123456789
PPL_SCHEDULE_URL=https://example.org/api/schedule.json
PPL_SITE_URL=https://example.org/
LEAD_MINUTES=5
POLL_INTERVAL_SEC=60
STATE_FILE=./notified.json
DRY_RUN=0
```

- [ ] **Step 3: Install and verify**

Run: `python3 -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]" && pytest`
Expected: no tests collected (pass)

- [ ] **Step 4: Commit**

```bash
git add pyproject.toml .env.example bot/__init__.py tests/fixtures/schedule.json
git commit -m "Add project scaffold for schedule reminder bot"
```

---

### Task 2: Schedule Fetch and Parse

**Files:**
- Create: `bot/schedule.py`
- Create: `tests/test_schedule.py`

**Interfaces:**
- Produces:
  - `@dataclass ScheduleItem` with fields `kind: str`, `start: datetime`, `end: datetime`, `title: str`, `chair: str | None`, `group: str | None`, `presentations: list[dict]`
  - `@dataclass Schedule` with fields `timezone: ZoneInfo`, `items: list[ScheduleItem]`
  - `def load_schedule_json(data: dict) -> Schedule`
  - `def fetch_schedule(url: str, *, client: httpx.Client | None = None) -> Schedule`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_schedule.py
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_schedule.py::test_load_schedule_json_parses_timezone_and_start -v`
Expected: FAIL with `ModuleNotFoundError` or `ImportError`

- [ ] **Step 3: Write minimal implementation**

```python
# bot/schedule.py
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx


@dataclass(frozen=True)
class ScheduleItem:
    kind: str
    start: datetime
    end: datetime
    title: str
    chair: str | None
    group: str | None
    presentations: list[dict]


@dataclass(frozen=True)
class Schedule:
    timezone: ZoneInfo
    items: list[ScheduleItem]


def load_schedule_json(data: dict) -> Schedule:
    tz = ZoneInfo(data["conference"]["timezone"])
    items: list[ScheduleItem] = []
    for raw in data["items"]:
        items.append(
            ScheduleItem(
                kind=raw["kind"],
                start=datetime.fromisoformat(raw["start"]),
                end=datetime.fromisoformat(raw["end"]),
                title=raw["title"],
                chair=raw.get("chair"),
                group=raw.get("group"),
                presentations=list(raw.get("presentations") or []),
            )
        )
    return Schedule(timezone=tz, items=items)


def fetch_schedule(url: str, *, client: httpx.Client | None = None) -> Schedule:
    owns_client = client is None
    client = client or httpx.Client(timeout=10.0)
    try:
        response = client.get(url)
        response.raise_for_status()
        return load_schedule_json(response.json())
    finally:
        if owns_client:
            client.close()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_schedule.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add bot/schedule.py tests/test_schedule.py
git commit -m "Parse schedule.json into typed Schedule objects"
```

---

### Task 3: 5-Minute-Before Detection and Dedup State

**Files:**
- Create: `bot/notifier.py`
- Create: `tests/test_notifier.py`

**Interfaces:**
- Consumes: `Schedule`, `ScheduleItem` from `bot.schedule`
- Produces:
  - `def item_key(item: ScheduleItem) -> str`  → `"{iso_start}|{title}"`
  - `class NotifierState` with `def is_notified(self, key: str) -> bool`, `def mark_notified(self, key: str) -> None`, `def save(self) -> None`
  - `def due_items(schedule: Schedule, now: datetime, *, lead_minutes: int, state: NotifierState) -> list[ScheduleItem]`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_notifier.py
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_notifier.py -v`
Expected: FAIL

- [ ] **Step 3: Write minimal implementation**

```python
# bot/notifier.py
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from bot.schedule import Schedule, ScheduleItem


def item_key(item: ScheduleItem) -> str:
    return f"{item.start.isoformat()}|{item.title}"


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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_notifier.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add bot/notifier.py tests/test_notifier.py
git commit -m "Detect schedule items due for 5-minute reminders"
```

---

### Task 4: Slack Message Formatting

**Files:**
- Create: `bot/format.py`
- Create: `tests/test_format.py`

**Interfaces:**
- Consumes: `ScheduleItem`
- Produces: `def format_reminder(item: ScheduleItem, *, site_url: str, lead_minutes: int) -> str`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_format.py
from datetime import datetime
from zoneinfo import ZoneInfo

from bot.format import format_reminder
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_format.py -v`
Expected: FAIL

- [ ] **Step 3: Write minimal implementation**

```python
# bot/format.py
from __future__ import annotations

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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_format.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add bot/format.py tests/test_format.py
git commit -m "Format Slack reminder messages per schedule item kind"
```

---

### Task 5: Config, Slack Client, and Main Loop

**Files:**
- Create: `bot/config.py`
- Create: `bot/slack_client.py`
- Create: `bot/main.py`
- Create: `README.md`

**Interfaces:**
- Consumes: all modules from Tasks 2–4
- Produces:
  - `@dataclass Config` loaded from environment
  - `def post_message(token: str, channel: str, text: str) -> None`
  - `def main() -> None` — infinite loop: fetch → due → format → post → sleep

- [ ] **Step 1: Implement config.py**

```python
# bot/config.py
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
```

- [ ] **Step 2: Implement slack_client.py**

```python
# bot/slack_client.py
from __future__ import annotations

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError


def post_message(token: str, channel: str, text: str) -> None:
    client = WebClient(token=token)
    try:
        client.chat_postMessage(channel=channel, text=text)
    except SlackApiError as exc:
        raise RuntimeError(f"Slack API error: {exc.response['error']}") from exc
```

- [ ] **Step 3: Implement main.py**

```python
# bot/main.py
from __future__ import annotations

import logging
import time
from datetime import datetime

from bot.config import Config
from bot.format import format_reminder
from bot.notifier import NotifierState, due_items, item_key
from bot.schedule import fetch_schedule
from bot.slack_client import post_message

log = logging.getLogger(__name__)


def run_once(config: Config, state: NotifierState) -> None:
    schedule = fetch_schedule(config.schedule_url)
    now = datetime.now(schedule.timezone)
    for item in due_items(schedule, now, lead_minutes=config.lead_minutes, state=state):
        text = format_reminder(item, site_url=config.site_url, lead_minutes=config.lead_minutes)
        if config.dry_run:
            log.info("DRY_RUN reminder:\n%s", text)
        else:
            post_message(config.slack_bot_token, config.slack_channel_id, text)
        state.mark_notified(item_key(item))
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
```

- [ ] **Step 4: Manual dry-run**

Run: `DRY_RUN=1 SLACK_BOT_TOKEN=x SLACK_CHANNEL_ID=x PPL_SCHEDULE_URL=file:///path/to/fixture PPL_SITE_URL=https://example.org/ python -m bot.main`
Note: `fetch_schedule` uses httpx; for local file testing, add a `--once` flag or point URL to deployed staging JSON.

- [ ] **Step 5: Commit**

```bash
git add bot/config.py bot/slack_client.py bot/main.py README.md
git commit -m "Add main polling loop and Slack posting"
```

---

### Task 6: Deployment (Fly.io)

**Files:**
- Create: `Dockerfile`
- Modify: `README.md` (deployment section)

- [ ] **Step 1: Create Dockerfile**

```dockerfile
FROM python:3.13-slim
WORKDIR /app
COPY pyproject.toml .
COPY bot ./bot
RUN pip install --no-cache-dir .
VOLUME ["/data"]
ENV STATE_FILE=/data/notified.json
CMD ["python", "-m", "bot.main"]
```

- [ ] **Step 2: Document Fly.io setup in README**

Include:
- `fly launch`
- `fly secrets set SLACK_BOT_TOKEN=... SLACK_CHANNEL_ID=... PPL_SCHEDULE_URL=... PPL_SITE_URL=...`
- `fly volumes create ppl_bot_state --size 1`
- mount at `/data`

- [ ] **Step 3: Commit**

```bash
git add Dockerfile README.md
git commit -m "Add Fly.io deployment configuration"
```

---

## Slack App Setup Checklist

1. Create app at https://api.slack.com/apps
2. OAuth scopes: `chat:write`, `chat:write.public`
3. Install to workspace → copy Bot User OAuth Token
4. Invite bot to target channel: `/invite @PPL Bot`
5. Copy channel ID from Slack UI

## Operational Runbook

| When | Action |
|------|--------|
| Before conference | Deploy bot, set `DRY_RUN=1` and verify messages in test channel |
| Day 0 | Switch to production channel, `DRY_RUN=0` |
| Program updated on site | Rebuild and redeploy site; bot picks up changes on next fetch (within 1 min) |
| After conference | Stop Fly.io app; archive repo state |

## Out of Scope (v1)

- Slash commands (`/now`, `/next`)
- Skipping `break` items (add `SKIP_KINDS` env later if noisy)
- Retry/backoff for Slack rate limits (unlikely at ~30 posts/day)
- JSON schema validation against site repo

## Estimate

| Phase | Effort |
|-------|--------|
| Tasks 1–4 (core + tests) | 1 day |
| Task 5 (integration) | 0.5 day |
| Task 6 (deploy + manual test) | 0.5 day |
| **Total** | **~2 days** |

---

## Self-Review

- [x] Spec: 5-minute-before posting → Task 3 `due_items`
- [x] Spec: read schedule from site → Task 2 `fetch_schedule`
- [x] Spec: simple, no interactive commands → Out of Scope section
- [x] Spec: separate repo → this repository
- [x] All tasks have file paths, code, and test commands
- [x] Type names consistent across tasks (`ScheduleItem`, `NotifierState`, `format_reminder`)
