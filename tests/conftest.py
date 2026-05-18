"""
conftest.py — Shared pytest fixtures for Student Sim.

Sets required environment variables at import time so config.py does not
raise EnvironmentError during test collection.

Available fixtures (all function-scoped unless noted):
  mock_bot          — MagicMock(spec=commands.Bot)
  mock_interaction  — MagicMock discord.Interaction with response.send_message as AsyncMock
  sim_cog           — SimCommands instance wired to mock_bot
"""

import os
import pytest
from unittest.mock import AsyncMock, MagicMock

# Must be set before config.py is imported anywhere in the test session
os.environ.setdefault("DISCORD_TOKEN", "test_token_placeholder")
os.environ.setdefault("APP_ID", "000000000000000000")


@pytest.fixture
def mock_bot():
    """Minimal mock of commands.Bot."""
    from discord.ext import commands
    return MagicMock(spec=commands.Bot)


@pytest.fixture
def mock_interaction():
    """Mock discord.Interaction with response, followup, and channel as AsyncMocks."""
    import discord
    interaction = MagicMock(spec=discord.Interaction)
    interaction.response = AsyncMock()
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.followup = AsyncMock()
    interaction.followup.send = AsyncMock()
    # channel mock for webhook operations
    interaction.channel = AsyncMock(spec=discord.TextChannel)
    interaction.channel.webhooks = AsyncMock(return_value=[])
    interaction.channel.create_webhook = AsyncMock(return_value=AsyncMock(spec=discord.Webhook))
    return interaction


@pytest.fixture
def sim_cog(mock_bot):
    """SimCommands cog instance for testing command handlers directly."""
    from commands import SimCommands
    return SimCommands(mock_bot)


@pytest.fixture(autouse=True)
def clear_active_simulations():
    """Reset the active simulations registry before and after every test."""
    from simulation import _active
    _active.clear()
    yield
    _active.clear()
