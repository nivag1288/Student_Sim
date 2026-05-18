"""
webhook_manager.py — Webhook utilities for posting as student personas.

Discord webhooks let the bot post messages with custom usernames and avatars,
making each student appear as a distinct user in the channel rather than all
messages coming from a single bot account.

Strategy:
  One webhook named WEBHOOK_NAME is created per channel and reused on
  subsequent calls. It is identified by name so it survives bot restarts
  without needing to persist any IDs externally.

Public API:
  get_or_create_webhook(channel)               -> discord.Webhook
  post_as_student(webhook, content, name, url) -> None
  split_message(content, limit)                -> list[str]
"""

import discord

WEBHOOK_NAME = "StudentSim"
MAX_MESSAGE_LENGTH = 2000


async def get_or_create_webhook(channel: discord.TextChannel) -> discord.Webhook:
    """Return the StudentSim webhook for this channel, creating it if absent.

    Fetches existing webhooks first to avoid creating duplicates on restart.
    """
    existing = await channel.webhooks()
    for wh in existing:
        if wh.name == WEBHOOK_NAME:
            return wh
    return await channel.create_webhook(name=WEBHOOK_NAME)


async def post_as_student(
    webhook: discord.Webhook,
    content: str,
    name: str,
    avatar_url: str | None = None,
) -> None:
    """Post content to Discord appearing as the given student persona.

    Long messages are split automatically to stay under Discord's 2000-char
    limit. avatar_url is optional — omitting it uses Discord's default avatar.
    """
    parts = split_message(content)
    for part in parts:
        kwargs: dict = {"content": part, "username": name}
        if avatar_url:
            kwargs["avatar_url"] = avatar_url
        await webhook.send(**kwargs)


def split_message(content: str, limit: int = MAX_MESSAGE_LENGTH) -> list[str]:
    """Split content into chunks each at most `limit` characters long.

    Prefers splitting at the last newline within the limit to avoid cutting
    sentences mid-line. Falls back to a hard split when no newline is found.
    """
    if len(content) <= limit:
        return [content]

    parts: list[str] = []
    while len(content) > limit:
        split_at = content.rfind("\n", 0, limit)
        if split_at == -1:
            split_at = limit
        parts.append(content[:split_at])
        content = content[split_at:].lstrip("\n")

    if content:
        parts.append(content)

    return parts
