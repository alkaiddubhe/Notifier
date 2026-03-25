import os
import json
import urllib.request
from typing import Optional


def _get_webhook_url(webhook_url: Optional[str] = None) -> str:
    url = webhook_url or os.environ.get("FEISHU_WEBHOOK_URL")
    if not url:
        raise ValueError(
            "Feishu webhook URL is required. "
            "Pass it directly or set the FEISHU_WEBHOOK_URL environment variable."
        )
    return url


def _post(url: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send_text(message: str, webhook_url: Optional[str] = None) -> dict:
    """Send a plain text message to Feishu."""
    url = _get_webhook_url(webhook_url)
    payload = {"msg_type": "text", "content": {"text": message}}
    return _post(url, payload)


def send_card(
    title: str,
    content: str,
    fields: Optional[dict] = None,
    webhook_url: Optional[str] = None,
) -> dict:
    """Send a rich text card message to Feishu.

    Args:
        title: Card title.
        content: Main body text.
        fields: Optional key-value pairs shown as a table, e.g. {"loss": "0.1", "acc": "95%"}.
        webhook_url: Override the FEISHU_WEBHOOK_URL environment variable.
    """
    url = _get_webhook_url(webhook_url)

    elements = [
        {
            "tag": "div",
            "text": {"tag": "lark_md", "content": content},
        }
    ]

    if fields:
        field_lines = "\n".join(f"**{k}**: {v}" for k, v in fields.items())
        elements.append({
            "tag": "div",
            "text": {"tag": "lark_md", "content": field_lines},
        })

    payload = {
        "msg_type": "interactive",
        "card": {
            "header": {
                "title": {"tag": "plain_text", "content": title},
                "template": "blue",
            },
            "elements": elements,
        },
    }
    return _post(url, payload)


class FeishuNotifier:
    """Stateful notifier that remembers the webhook URL and optional default title."""

    def __init__(self, webhook_url: Optional[str] = None, default_title: str = "Notification"):
        self.webhook_url = webhook_url or os.environ.get("FEISHU_WEBHOOK_URL")
        if not self.webhook_url:
            raise ValueError(
                "Feishu webhook URL is required. "
                "Pass it directly or set the FEISHU_WEBHOOK_URL environment variable."
            )
        self.default_title = default_title

    def text(self, message: str) -> dict:
        """Send a plain text message."""
        return send_text(message, webhook_url=self.webhook_url)

    def card(self, content: str, title: Optional[str] = None, fields: Optional[dict] = None) -> dict:
        """Send a card message."""
        return send_card(
            title=title or self.default_title,
            content=content,
            fields=fields,
            webhook_url=self.webhook_url,
        )

    def done(self, title: str = "Task Finished", message: str = "Done.", fields: Optional[dict] = None) -> dict:
        """Convenience method: send a 'task complete' notification."""
        return self.card(content=message, title=title, fields=fields)
