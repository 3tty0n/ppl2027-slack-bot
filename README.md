# PPL 2027 Slack Bot

Posts to a Slack channel what is about to start, 5 minutes before each event in the conference schedule. When a poster session is due, it also posts each C3 paper (title and authors) to the matching poster-day channel.

## How it works

A long-running Python process polls `{SITE}/api/schedule.json` and `{SITE}/api/accepted.json` once per minute, detects items whose start time is within 5 minutes, formats a message, and posts it via Slack Web API. For poster sessions (groups A/B/C on days 1/2/3), it posts one message per C3 paper to `#poster-day1`, `#poster-day2`, or `#poster-day3`.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
# Edit .env with your Slack token, channel ID, and schedule URL
```

## Environment variables

| Variable | Description |
|----------|-------------|
| `SLACK_BOT_TOKEN` | Bot User OAuth Token (`xoxb-...`) |
| `SLACK_CHANNEL_ID` | Target channel ID |
| `PPL_SCHEDULE_URL` | URL to `schedule.json` |
| `PPL_SITE_URL` | Conference site base URL (for links) |
| `PPL_ACCEPTED_URL` | URL to `accepted.json` (default: `{PPL_SITE_URL}/api/accepted.json`) |
| `SLACK_POSTER_DAY1_CHANNEL_ID` | Channel for poster group A (day 1) |
| `SLACK_POSTER_DAY2_CHANNEL_ID` | Channel for poster group B (day 2) |
| `SLACK_POSTER_DAY3_CHANNEL_ID` | Channel for poster group C (day 3) |
| `LEAD_MINUTES` | Minutes before start to notify (default: 5) |
| `POLL_INTERVAL_SEC` | Poll interval in seconds (default: 60) |
| `STATE_FILE` | Path to dedup state JSON (default: `./notified.json`) |
| `DRY_RUN` | Set to `1` to log messages without posting |

## Run locally

```bash
source .venv/bin/activate
python -m bot.main
```

Or use the installed script:

```bash
ppl-bot
```

Set `DRY_RUN=1` to verify message formatting without posting to Slack.

## Tests

```bash
pytest
```

## Slack app setup

1. Create an app at https://api.slack.com/apps
2. OAuth scopes: `chat:write`, `chat:write.public`
3. Install to workspace and copy the Bot User OAuth Token
4. Invite the bot to the target channel: `/invite @YourBot`
5. Copy the channel ID from Slack
6. Invite the bot to `#poster-day1`, `#poster-day2`, and `#poster-day3`, and set the three `SLACK_POSTER_DAY*_CHANNEL_ID` variables

## Deployment (Fly.io)

```bash
fly launch
fly secrets set \
  SLACK_BOT_TOKEN=xoxb-... \
  SLACK_CHANNEL_ID=C0123456789 \
  PPL_SCHEDULE_URL=https://example.org/api/schedule.json \
  PPL_SITE_URL=https://example.org/ \
  SLACK_POSTER_DAY1_CHANNEL_ID=C0123456789 \
  SLACK_POSTER_DAY2_CHANNEL_ID=C0123456790 \
  SLACK_POSTER_DAY3_CHANNEL_ID=C0123456791
fly volumes create ppl_bot_state --size 1
```

Mount the volume at `/data` in `fly.toml` so notification state persists across restarts:

```toml
[mounts]
  source = "ppl_bot_state"
  destination = "/data"
```

Deploy:

```bash
fly deploy
```

The Dockerfile sets `STATE_FILE=/data/notified.json` by default.

## Operational notes

| When | Action |
|------|--------|
| Before conference | Deploy with `DRY_RUN=1`, verify messages in a test channel |
| Day 0 | Switch to production channel, set `DRY_RUN=0` |
| Program updated on site | Bot picks up changes on next fetch (within 1 min) |
| After conference | Stop the Fly.io app |
