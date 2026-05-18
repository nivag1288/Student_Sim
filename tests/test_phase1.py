"""
test_phase1.py — Phase 1 tests: config loading and slash command skeleton.

Coverage targets: config.py, commands.py
Gate: all tests pass, ≥70% combined coverage on config.py and commands.py.

Run:
    pytest tests/test_phase1.py -v --cov=config --cov=commands --cov-report=term-missing
"""

import os
import pytest
from unittest.mock import MagicMock


# ------------------------------------------------------------------ #
# config.py                                                            #
# ------------------------------------------------------------------ #

def test_config_loads_discord_token():
    """DISCORD_TOKEN is read from the environment."""
    import config
    assert config.DISCORD_TOKEN == os.environ["DISCORD_TOKEN"]


def test_config_loads_app_id():
    """APP_ID is read from the environment."""
    import config
    assert config.APP_ID == os.environ["APP_ID"]


def test_config_ollama_url_has_default():
    """OLLAMA_URL has a default pointing to localhost."""
    import config
    assert "localhost" in config.OLLAMA_URL


def test_config_ollama_model_has_default():
    """OLLAMA_MODEL has a non-empty default."""
    import config
    assert config.OLLAMA_MODEL


def test_config_require_raises_on_missing_key(monkeypatch):
    """_require raises EnvironmentError when the env var is not set."""
    from config import _require
    monkeypatch.delenv("DISCORD_TOKEN", raising=False)
    with pytest.raises(EnvironmentError, match="DISCORD_TOKEN"):
        _require("DISCORD_TOKEN")


# ------------------------------------------------------------------ #
# commands.py — structure                                              #
# ------------------------------------------------------------------ #

def test_startsim_command_registered(sim_cog):
    """/startsim is present in the cog's app command list."""
    names = [cmd.name for cmd in sim_cog.__cog_app_commands__]
    assert "startsim" in names


def test_stopsim_command_registered(sim_cog):
    """/stopsim is present in the cog's app command list."""
    names = [cmd.name for cmd in sim_cog.__cog_app_commands__]
    assert "stopsim" in names


def test_startsim_has_turns_parameter(sim_cog):
    """/startsim exposes a 'turns' parameter."""
    cmd = next(c for c in sim_cog.__cog_app_commands__ if c.name == "startsim")
    assert "turns" in cmd._params


def test_startsim_turns_has_four_choices(sim_cog):
    """/startsim turns parameter has exactly 4 choices."""
    cmd = next(c for c in sim_cog.__cog_app_commands__ if c.name == "startsim")
    choices = cmd._params["turns"].choices
    assert len(choices) == 4


# ------------------------------------------------------------------ #
# commands.py — behavior                                               #
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_startsim_defers_response(sim_cog, mock_interaction):
    """_handle_startsim defers the interaction (required for async work)."""
    await sim_cog._handle_startsim(mock_interaction, turns=None)
    mock_interaction.response.defer.assert_called_once()


@pytest.mark.asyncio
async def test_startsim_sends_followup(sim_cog, mock_interaction):
    """_handle_startsim sends a followup message after deferring."""
    await sim_cog._handle_startsim(mock_interaction, turns=None)
    mock_interaction.followup.send.assert_called_once()


@pytest.mark.asyncio
async def test_startsim_default_turns_is_five(sim_cog, mock_interaction):
    """_handle_startsim defaults to 5 turns when turns is None."""
    await sim_cog._handle_startsim(mock_interaction, turns=None)
    message = mock_interaction.followup.send.call_args[0][0]
    assert "5" in message


@pytest.mark.asyncio
async def test_startsim_uses_provided_turns(sim_cog, mock_interaction):
    """_handle_startsim reflects the chosen turn count in its followup."""
    mock_choice = MagicMock()
    mock_choice.value = 8
    await sim_cog._handle_startsim(mock_interaction, turns=mock_choice)
    message = mock_interaction.followup.send.call_args[0][0]
    assert "8" in message


@pytest.mark.asyncio
async def test_stopsim_sends_message(sim_cog, mock_interaction):
    """_handle_stopsim calls interaction.response.send_message once."""
    await sim_cog._handle_stopsim(mock_interaction)
    mock_interaction.response.send_message.assert_called_once()
