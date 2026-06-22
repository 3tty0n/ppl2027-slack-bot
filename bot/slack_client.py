from __future__ import annotations

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError


def post_message(token: str, channel: str, text: str) -> None:
    client = WebClient(token=token)
    try:
        client.chat_postMessage(channel=channel, text=text)
    except SlackApiError as exc:
        raise RuntimeError(f"Slack API error: {exc.response['error']}") from exc
