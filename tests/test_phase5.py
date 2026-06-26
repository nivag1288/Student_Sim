"""
test_phase5.py — Phase 5 tests: edge cases and polish.

Coverage targets: commands.py (already-running guard), simulation.py (transcript
format, Ollama fallback continuity).
Gate: all tests pass, ≥70% combined coverage on commands.py and simulation.py.

Run:
    pytest tests/test_phase5.py -v --cov=commands --cov=simulation --cov-report=term-missing
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from simulation import (
    OllamaError,
    create_simulation,
    is_running,
    run_simulation,
)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers (shared with test_phase4 pattern)
# ─────────────────────────────────────────────────────────────────────────────

def make_students(n: int = 2) -> list[dict]:
    import personalities
    return [
        {
            "name": f"Bot{i}",
            "emoji": "🎓",
            "avatar_url": None,
            "personality": personalities.OVERACHIEVER,
            "system_prompt": f"You are Bot{i}. " + personalities.OVERACHIEVER,
        }
        for i in range(n)
    ]


def make_mock_channel(channel_id: int = 1, fake_messages=None):
    channel = AsyncMock()
    channel.id = channel_id
    msgs = fake_messages or []

    async def _history(limit=15):
        for msg in msgs:
            yield msg

    channel.history = _history
    return channel


# ─────────────────────────────────────────────────────────────────────────────
# /startsim — already-running guard
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_startsim_rejected_if_already_running(sim_cog, mock_interaction):
    """_handle_startsim sends an error message without deferring when sim is running."""
    mock_interaction.channel.id = 55
    create_simulation(55, "some topic", 3)

    await sim_cog._handle_startsim(mock_interaction, turns=None)

    # Should reject with send_message, not proceed to defer
    mock_interaction.response.send_message.assert_called_once()
    mock_interaction.response.defer.assert_not_called()


@pytest.mark.asyncio
async def test_startsim_rejection_message_mentions_stopsim(sim_cog, mock_interaction):
    """The rejection message tells the user to use /stopsim."""
    mock_interaction.channel.id = 56
    create_simulation(56, "topic", 3)

    await sim_cog._handle_startsim(mock_interaction, turns=None)

    message = mock_interaction.response.send_message.call_args[0][0]
    assert "stopsim" in message.lower()


@pytest.mark.asyncio
async def test_startsim_allowed_in_different_channel(sim_cog, mock_interaction):
    """_handle_startsim proceeds normally when only a *different* channel has a running sim."""
    create_simulation(99, "topic", 3)         # running in channel 99
    mock_interaction.channel.id = 100          # this interaction is on channel 100

    with patch("commands.random.choice", return_value="test topic"), \
         patch("commands.create_simulation", return_value=MagicMock(channel_id=100)), \
         patch("commands.asyncio.create_task"):

        await sim_cog._handle_startsim(mock_interaction, turns=None)

    mock_interaction.response.defer.assert_called_once()


@pytest.mark.asyncio
async def test_startsim_proceeds_after_previous_sim_completes(sim_cog, mock_interaction, tmp_path, monkeypatch):
    """A second /startsim works once the first sim has finished and cleaned up."""
    monkeypatch.chdir(tmp_path)
    channel = make_mock_channel(channel_id=77)
    mock_interaction.channel = channel
    students = make_students(1)

    # Run first sim to completion
    sim1 = create_simulation(77, "topic 1", 1)
    with patch("simulation.generate", new=AsyncMock(return_value="hi")), \
         patch("simulation.post_as_student", new=AsyncMock()), \
         patch("simulation.asyncio.sleep", new=AsyncMock()):
        await run_simulation(channel, sim1, students, webhook=AsyncMock())

    # Channel 77 should now be free
    assert not is_running(77)

    # Second /startsim should proceed
    with patch("commands.random.choice", return_value="topic 2"), \
         patch("commands.create_simulation", return_value=MagicMock(channel_id=77)), \
         patch("commands.asyncio.create_task"):
        await sim_cog._handle_startsim(mock_interaction, turns=None)

    mock_interaction.response.defer.assert_called_once()


# ─────────────────────────────────────────────────────────────────────────────
# Ollama fallback — confirmation from simulation layer
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_ollama_error_posts_ellipsis_fallback(tmp_path, monkeypatch):
    """When generate() raises OllamaError, '...' is posted and the sim continues."""
    monkeypatch.chdir(tmp_path)
    students = make_students(1)
    channel = make_mock_channel()
    sim = create_simulation(channel.id, "topic", 1)

    posted: list[str] = []

    async def _fake_post(webhook, content, name, avatar_url=None):
        posted.append(content)

    with patch("simulation.generate", side_effect=OllamaError("down")), \
         patch("simulation.post_as_student", side_effect=_fake_post), \
         patch("simulation.asyncio.sleep", new=AsyncMock()):
        result = await run_simulation(channel, sim, students, webhook=AsyncMock())

    assert result.status == "complete"
    assert all(c == "..." for c in posted)


@pytest.mark.asyncio
async def test_sim_continues_after_single_student_ollama_error(tmp_path, monkeypatch):
    """An OllamaError for one student does not abort the rest of the turn."""
    monkeypatch.chdir(tmp_path)
    students = make_students(3)
    channel = make_mock_channel()
    sim = create_simulation(channel.id, "topic", 1)

    call_count = 0

    async def _flaky_generate(system, prompt):
        nonlocal call_count
        call_count += 1
        if call_count == 2:  # second student fails
            raise OllamaError("timeout")
        return "a response"

    with patch("simulation.generate", side_effect=_flaky_generate), \
         patch("simulation.post_as_student", new=AsyncMock()) as mock_post, \
         patch("simulation.asyncio.sleep", new=AsyncMock()):
        result = await run_simulation(channel, sim, students, webhook=AsyncMock())

    # All 3 students in the turn should still post (1 seed + 3 turn posts)
    assert mock_post.call_count == 1 + 3
    assert result.status == "complete"


# ─────────────────────────────────────────────────────────────────────────────
# Transcript format
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_transcript_uses_caret_block_format(tmp_path, monkeypatch):
    """Transcript entries use the ^* Name:... *^ block format."""
    monkeypatch.chdir(tmp_path)
    students = make_students(1)
    channel = make_mock_channel()
    sim = create_simulation(channel.id, "topic", 1)

    with patch("simulation.generate", new=AsyncMock(return_value="hello")), \
         patch("simulation.post_as_student", new=AsyncMock()), \
         patch("simulation.asyncio.sleep", new=AsyncMock()):
        result = await run_simulation(channel, sim, students, webhook=AsyncMock())

    assert "^*" in result.transcript
    assert "*^" in result.transcript


@pytest.mark.asyncio
async def test_transcript_contains_personality_key(tmp_path, monkeypatch):
    """Transcript entries include the student's archetype key name."""
    monkeypatch.chdir(tmp_path)
    students = make_students(1)
    channel = make_mock_channel()
    sim = create_simulation(channel.id, "topic", 1)

    with patch("simulation.generate", new=AsyncMock(return_value="hey")), \
         patch("simulation.post_as_student", new=AsyncMock()), \
         patch("simulation.asyncio.sleep", new=AsyncMock()):
        result = await run_simulation(channel, sim, students, webhook=AsyncMock())

    assert "OVERACHIEVER" in result.transcript


@pytest.mark.asyncio
async def test_transcript_begins_with_header(tmp_path, monkeypatch):
    """Transcript starts with the standard header including the topic."""
    monkeypatch.chdir(tmp_path)
    students = make_students(1)
    channel = make_mock_channel()
    sim = create_simulation(channel.id, "Campus housing drama", 1)

    with patch("simulation.generate", new=AsyncMock(return_value="hey")), \
         patch("simulation.post_as_student", new=AsyncMock()), \
         patch("simulation.asyncio.sleep", new=AsyncMock()):
        result = await run_simulation(channel, sim, students, webhook=AsyncMock())

    assert "Campus housing drama" in result.transcript
    assert "Transcript Begin" in result.transcript


# ─────────────────────────────────────────────────────────────────────────────
# sanitize_response
# ─────────────────────────────────────────────────────────────────────────────

from simulation import sanitize_response


def test_sanitize_passes_through_clean_response():
    """A response with no Name: lines is returned unchanged."""
    text = "Honestly fluid mechanics is wrecking me this week."
    assert sanitize_response(text, "Alex") == text


def test_sanitize_strips_own_name_prefix():
    """'Alex: hey' with student_name='Alex' → 'hey' (prefix stripped)."""
    assert sanitize_response("Alex: hey there!", "Alex") == "hey there!"


def test_sanitize_strips_other_character_lines():
    """Lines belonging to other characters are removed entirely."""
    text = "This lab was rough.\nMarcus: Totally agree!\nJordan: Same here."
    result = sanitize_response(text, "Zoe")
    assert "Marcus" not in result
    assert "Jordan" not in result
    assert "This lab was rough." in result


def test_sanitize_keeps_content_before_script_bleed():
    """Content before the first other-character line is kept intact."""
    text = "I stayed up until 3am on this.\nMarcus: Dude same.\nJordan: Ugh."
    result = sanitize_response(text, "Alex")
    assert result == "I stayed up until 3am on this."


def test_sanitize_returns_ellipsis_when_nothing_left():
    """Returns '...' when the very first line belongs to another character."""
    text = "Marcus: Let's go!\nJordan: Yeah!"
    assert sanitize_response(text, "Alex") == "..."


def test_sanitize_handles_multiline_clean_response():
    """Multi-line responses with no script bleed are returned in full."""
    text = "The concrete beam held up!\nNobody expected that honestly.\nWild."
    assert sanitize_response(text, "Zoe") == text
