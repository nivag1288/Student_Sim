"""
test_phase2.py — Phase 2 tests: webhook creation, reuse, posting, and splitting.

Coverage target: webhook_manager.py ≥70%
Gate: all tests pass before moving to Phase 3.

Run:
    pytest tests/test_phase2.py -v --cov=webhook_manager --cov-report=term-missing
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
import discord

from webhook_manager import (
    get_or_create_webhook,
    post_as_student,
    split_message,
    WEBHOOK_NAME,
    MAX_MESSAGE_LENGTH,
)


# ------------------------------------------------------------------ #
# get_or_create_webhook                                                #
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_get_or_create_webhook_creates_when_none_exist():
    """Creates a new webhook when the channel has no existing webhooks."""
    channel = AsyncMock(spec=discord.TextChannel)
    new_wh = MagicMock(spec=discord.Webhook)
    channel.webhooks = AsyncMock(return_value=[])
    channel.create_webhook = AsyncMock(return_value=new_wh)

    result = await get_or_create_webhook(channel)

    channel.create_webhook.assert_called_once_with(name=WEBHOOK_NAME)
    assert result is new_wh


@pytest.mark.asyncio
async def test_get_or_create_webhook_reuses_existing():
    """Returns the existing StudentSim webhook without creating a new one."""
    existing = MagicMock(spec=discord.Webhook)
    existing.name = WEBHOOK_NAME

    channel = AsyncMock(spec=discord.TextChannel)
    channel.webhooks = AsyncMock(return_value=[existing])
    channel.create_webhook = AsyncMock()

    result = await get_or_create_webhook(channel)

    channel.create_webhook.assert_not_called()
    assert result is existing


@pytest.mark.asyncio
async def test_get_or_create_webhook_ignores_other_webhooks():
    """Ignores webhooks with different names and creates a new StudentSim one."""
    other = MagicMock(spec=discord.Webhook)
    other.name = "SomeOtherBot"
    new_wh = MagicMock(spec=discord.Webhook)

    channel = AsyncMock(spec=discord.TextChannel)
    channel.webhooks = AsyncMock(return_value=[other])
    channel.create_webhook = AsyncMock(return_value=new_wh)

    result = await get_or_create_webhook(channel)

    channel.create_webhook.assert_called_once_with(name=WEBHOOK_NAME)
    assert result is new_wh


# ------------------------------------------------------------------ #
# post_as_student                                                      #
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_post_as_student_sends_with_username_and_avatar():
    """Sends content with the correct username and avatar_url."""
    webhook = AsyncMock(spec=discord.Webhook)

    await post_as_student(webhook, "Hello!", "Alex 📚", "https://example.com/alex.png")

    webhook.send.assert_called_once_with(
        content="Hello!",
        username="Alex 📚",
        avatar_url="https://example.com/alex.png",
    )


@pytest.mark.asyncio
async def test_post_as_student_omits_avatar_when_none():
    """Does not include avatar_url in kwargs when it is not provided."""
    webhook = AsyncMock(spec=discord.Webhook)

    await post_as_student(webhook, "Hello!", "Jordan 🎨")

    call_kwargs = webhook.send.call_args[1]
    assert "avatar_url" not in call_kwargs
    assert call_kwargs["username"] == "Jordan 🎨"


@pytest.mark.asyncio
async def test_post_as_student_splits_long_message():
    """Calls webhook.send multiple times when content exceeds 2000 chars."""
    webhook = AsyncMock(spec=discord.Webhook)
    long_content = "word\n" * 500  # well over 2000 chars

    await post_as_student(webhook, long_content, "Sam 🏀")

    assert webhook.send.call_count > 1


# ------------------------------------------------------------------ #
# split_message                                                        #
# ------------------------------------------------------------------ #

def test_split_message_short_returns_single_chunk():
    """Content under the limit is returned as a single-element list."""
    result = split_message("short message")
    assert result == ["short message"]


def test_split_message_exactly_at_limit_is_not_split():
    """Content exactly at the limit is not split."""
    content = "x" * MAX_MESSAGE_LENGTH
    result = split_message(content)
    assert len(result) == 1


def test_split_message_over_limit_splits_at_newline():
    """Content over the limit splits at the last newline within the limit."""
    first_line = "first line"
    content = first_line + "\n" + "x" * MAX_MESSAGE_LENGTH
    result = split_message(content)
    assert len(result) == 2
    assert result[0] == first_line


def test_split_message_no_newline_hard_splits():
    """Content with no newlines is hard-split at the character limit."""
    content = "x" * (MAX_MESSAGE_LENGTH + 500)
    result = split_message(content)
    assert len(result) == 2
    assert all(len(part) <= MAX_MESSAGE_LENGTH for part in result)


def test_split_message_all_parts_within_limit():
    """Every chunk produced is within the character limit."""
    content = ("word " * 600) + "\n" + ("x " * 600)
    result = split_message(content)
    assert all(len(part) <= MAX_MESSAGE_LENGTH for part in result)


def test_split_message_custom_limit():
    """Custom limit parameter is respected."""
    content = "abcdef"
    result = split_message(content, limit=3)
    assert all(len(part) <= 3 for part in result)
