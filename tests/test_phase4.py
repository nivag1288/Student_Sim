"""
test_phase4.py — Phase 4 tests: Ollama client and simulation loop.

Coverage targets: ollama_client.py, simulation.py
Gate: all tests pass, ≥70% combined coverage.

Run:
    pytest tests/test_phase4.py -v --cov=ollama_client --cov=simulation --cov-report=term-missing
"""

import asyncio
import os
import pytest
from unittest.mock import AsyncMock, MagicMock, patch, mock_open

import aiohttp

from ollama_client import OllamaError, generate
from simulation import (
    SimulationState,
    build_context,
    create_simulation,
    get_personality_key,
    get_simulation,
    is_running,
    run_simulation,
    save_transcript,
    stop_simulation,
)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def make_students(n: int = 2) -> list[dict]:
    """Return a small list of minimal student dicts for testing."""
    import personalities
    return [
        {
            "name": f"Student{i}",
            "emoji": "🎓",
            "avatar_url": None,
            "personality": personalities.OVERACHIEVER,
            "system_prompt": f"You are Student{i}. " + personalities.OVERACHIEVER,
        }
        for i in range(n)
    ]


def make_mock_channel(fake_messages=None):
    """Return an AsyncMock channel with a working history async generator."""
    channel = AsyncMock()
    channel.id = 999

    msgs = fake_messages or []

    async def _history(limit=15):
        for msg in msgs:
            yield msg

    channel.history = _history
    return channel


def make_fake_message(content: str, author_name: str = "User") -> MagicMock:
    msg = MagicMock()
    msg.content = content
    msg.author = MagicMock()
    msg.author.display_name = author_name
    return msg


# ─────────────────────────────────────────────────────────────────────────────
# ollama_client.py
# ─────────────────────────────────────────────────────────────────────────────

def _make_aiohttp_session_mock(resp_mock=None, post_side_effect=None):
    """Build a properly structured mock for aiohttp.ClientSession.

    aiohttp uses nested async context managers:
      async with ClientSession() as session:
          async with session.post(...) as resp:
              ...

    session.post() must be a *regular* callable returning an async CM,
    not a coroutine — that's why MagicMock (not AsyncMock) is used here.
    """
    session = MagicMock()
    session.__aenter__ = AsyncMock(return_value=session)
    session.__aexit__ = AsyncMock(return_value=False)

    if post_side_effect is not None:
        session.post.side_effect = post_side_effect
    else:
        post_cm = MagicMock()
        post_cm.__aenter__ = AsyncMock(return_value=resp_mock)
        post_cm.__aexit__ = AsyncMock(return_value=False)
        session.post.return_value = post_cm

    return session


@pytest.mark.asyncio
async def test_generate_returns_response_string():
    """generate() returns the 'response' field from Ollama JSON."""
    mock_resp = MagicMock()
    mock_resp.status = 200
    mock_resp.json = AsyncMock(return_value={"response": "Hello there!"})
    session = _make_aiohttp_session_mock(resp_mock=mock_resp)

    with patch("ollama_client.aiohttp.ClientSession", return_value=session):
        result = await generate("sys", "prompt")

    assert result == "Hello there!"


@pytest.mark.asyncio
async def test_generate_raises_on_non_200_status():
    """generate() raises OllamaError when Ollama returns a non-200 status."""
    mock_resp = MagicMock()
    mock_resp.status = 500
    session = _make_aiohttp_session_mock(resp_mock=mock_resp)

    with patch("ollama_client.aiohttp.ClientSession", return_value=session):
        with pytest.raises(OllamaError, match="500"):
            await generate("sys", "prompt")


@pytest.mark.asyncio
async def test_generate_raises_on_client_error():
    """generate() raises OllamaError when aiohttp raises ClientError."""
    session = _make_aiohttp_session_mock(
        post_side_effect=aiohttp.ClientError("connection refused")
    )

    with patch("ollama_client.aiohttp.ClientSession", return_value=session):
        with pytest.raises(OllamaError, match="failed"):
            await generate("sys", "prompt")


@pytest.mark.asyncio
async def test_generate_raises_on_timeout():
    """generate() raises OllamaError when the request times out."""
    session = _make_aiohttp_session_mock(post_side_effect=asyncio.TimeoutError())

    with patch("ollama_client.aiohttp.ClientSession", return_value=session):
        with pytest.raises(OllamaError, match="timed out"):
            await generate("sys", "prompt")


# ─────────────────────────────────────────────────────────────────────────────
# simulation.py — pure functions
# ─────────────────────────────────────────────────────────────────────────────

def test_create_simulation_initial_state():
    """create_simulation sets the correct initial values."""
    sim = create_simulation(123, "Midterms stress", 5)
    assert sim.channel_id == 123
    assert sim.topic == "Midterms stress"
    assert sim.turns == 5
    assert sim.status == "running"
    assert sim.current_turn == 0
    assert sim.message_count == 0


def test_create_simulation_id_contains_channel():
    """Simulation ID includes the channel ID for easy identification."""
    sim = create_simulation(42, "topic", 3)
    assert "42" in sim.id


def test_create_simulation_registers_in_active():
    """create_simulation makes is_running() return True for that channel."""
    create_simulation(555, "topic", 3)
    assert is_running(555)


def test_get_simulation_returns_none_for_unknown_channel():
    """get_simulation returns None when no sim exists for the channel."""
    assert get_simulation(0) is None


def test_get_simulation_returns_state_after_create():
    """get_simulation returns the SimulationState after create_simulation."""
    sim = create_simulation(77, "topic", 3)
    assert get_simulation(77) is sim


def test_is_running_false_with_no_sim():
    """is_running returns False when no simulation exists."""
    assert not is_running(404)


def test_stop_simulation_sets_stopped_status():
    """stop_simulation changes status to 'stopped' and returns True."""
    sim = create_simulation(10, "topic", 3)
    result = stop_simulation(10)
    assert result is True
    assert sim.status == "stopped"


def test_stop_simulation_returns_false_when_no_sim():
    """stop_simulation returns False when there is no active sim."""
    assert stop_simulation(999) is False


def test_is_running_false_after_stop():
    """is_running returns False after stop_simulation is called."""
    create_simulation(20, "topic", 3)
    stop_simulation(20)
    assert not is_running(20)


def test_build_context_formats_messages():
    """build_context produces 'Name: content' lines for each message."""
    msgs = [
        make_fake_message("Hey!", "Alice"),
        make_fake_message("What's up?", "Bob"),
    ]
    result = build_context(msgs)
    assert "Alice: Hey!" in result
    assert "Bob: What's up?" in result


def test_build_context_skips_empty_messages():
    """build_context skips messages with empty or whitespace-only content."""
    msgs = [make_fake_message("", "Alice"), make_fake_message("   ", "Bob")]
    result = build_context(msgs)
    assert result == ""


def test_build_context_empty_list():
    """build_context returns an empty string for an empty message list."""
    assert build_context([]) == ""


def test_get_personality_key_known_archetype():
    """get_personality_key returns the correct key for a known personality."""
    import personalities
    student = {"personality": personalities.OVERACHIEVER}
    assert get_personality_key(student) == "OVERACHIEVER"


def test_get_personality_key_unknown_returns_unknown():
    """get_personality_key returns 'UNKNOWN' for an unrecognised personality."""
    student = {"personality": "some random string that is not a real personality"}
    assert get_personality_key(student) == "UNKNOWN"


def test_save_transcript_creates_file(tmp_path, monkeypatch):
    """save_transcript writes a file to the Transcripts directory."""
    monkeypatch.chdir(tmp_path)
    sim = create_simulation(1, "topic", 1)
    sim.transcript = "some content"
    path = save_transcript(sim)
    assert os.path.exists(path)


def test_save_transcript_file_contains_content(tmp_path, monkeypatch):
    """save_transcript writes the transcript text into the file."""
    monkeypatch.chdir(tmp_path)
    sim = create_simulation(2, "topic", 1)
    sim.transcript = "^* Name:Alex Personality:OVERACHIEVER\nHello! *^\n\n"
    path = save_transcript(sim)
    content = open(path).read()
    assert "Alex" in content
    assert "TRANSCRIPT COMPLETE" in content


# ─────────────────────────────────────────────────────────────────────────────
# simulation.py — async loop
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_sim_loop_runs_correct_number_of_posts(tmp_path, monkeypatch):
    """run_simulation calls post_as_student: 1 seed + N_students * N_turns times."""
    monkeypatch.chdir(tmp_path)
    students = make_students(2)
    channel = make_mock_channel()
    sim = create_simulation(channel.id, "Midterms", 2)
    webhook = AsyncMock()

    with patch("simulation.generate", new=AsyncMock(return_value="test reply")), \
         patch("simulation.post_as_student", new=AsyncMock()) as mock_post, \
         patch("simulation.asyncio.sleep", new=AsyncMock()):

        await run_simulation(channel, sim, students, webhook=webhook)

    # 1 seed + 2 turns × 2 students = 5 posts
    assert mock_post.call_count == 1 + 2 * 2


@pytest.mark.asyncio
async def test_sim_loop_status_is_complete_on_finish(tmp_path, monkeypatch):
    """run_simulation sets status to 'complete' after all turns."""
    monkeypatch.chdir(tmp_path)
    students = make_students(1)
    channel = make_mock_channel()
    sim = create_simulation(channel.id, "topic", 1)

    with patch("simulation.generate", new=AsyncMock(return_value="hi")), \
         patch("simulation.post_as_student", new=AsyncMock()), \
         patch("simulation.asyncio.sleep", new=AsyncMock()):

        result = await run_simulation(channel, sim, students, webhook=AsyncMock())

    assert result.status == "complete"


@pytest.mark.asyncio
async def test_sim_loop_respects_stop_flag(tmp_path, monkeypatch):
    """run_simulation exits after the seed when stop flag is set before turns begin."""
    monkeypatch.chdir(tmp_path)
    students = make_students(2)
    channel = make_mock_channel()
    sim = create_simulation(channel.id, "topic", 5)
    sim.status = "stopped"  # set before loop starts

    with patch("simulation.generate", new=AsyncMock(return_value="hi")), \
         patch("simulation.post_as_student", new=AsyncMock()) as mock_post, \
         patch("simulation.asyncio.sleep", new=AsyncMock()):

        result = await run_simulation(channel, sim, students, webhook=AsyncMock())

    # Only the seed message should be posted (1 post, not 1 + 5*2)
    assert mock_post.call_count == 1
    assert result.status == "stopped"


@pytest.mark.asyncio
async def test_sim_loop_transcript_saved_to_disk(tmp_path, monkeypatch):
    """run_simulation writes a transcript file after completing."""
    monkeypatch.chdir(tmp_path)
    students = make_students(1)
    channel = make_mock_channel()
    sim = create_simulation(channel.id, "topic", 1)

    with patch("simulation.generate", new=AsyncMock(return_value="reply")), \
         patch("simulation.post_as_student", new=AsyncMock()), \
         patch("simulation.asyncio.sleep", new=AsyncMock()):

        await run_simulation(channel, sim, students, webhook=AsyncMock())

    transcripts = list((tmp_path / "Transcripts").iterdir())
    assert len(transcripts) == 1


@pytest.mark.asyncio
async def test_sim_loop_transcript_contains_student_names(tmp_path, monkeypatch):
    """Transcript file contains the posting student's name."""
    monkeypatch.chdir(tmp_path)
    students = make_students(1)
    channel = make_mock_channel()
    sim = create_simulation(channel.id, "topic", 1)

    with patch("simulation.generate", new=AsyncMock(return_value="reply")), \
         patch("simulation.post_as_student", new=AsyncMock()), \
         patch("simulation.asyncio.sleep", new=AsyncMock()):

        result = await run_simulation(channel, sim, students, webhook=AsyncMock())

    assert "Student0" in result.transcript


@pytest.mark.asyncio
async def test_sim_loop_ollama_error_posts_fallback(tmp_path, monkeypatch):
    """OllamaError causes '...' to be posted rather than crashing the loop."""
    monkeypatch.chdir(tmp_path)
    students = make_students(1)
    channel = make_mock_channel()
    sim = create_simulation(channel.id, "topic", 1)

    with patch("simulation.generate", side_effect=OllamaError("down")), \
         patch("simulation.post_as_student", new=AsyncMock()) as mock_post, \
         patch("simulation.asyncio.sleep", new=AsyncMock()):

        result = await run_simulation(channel, sim, students, webhook=AsyncMock())

    assert result.status == "complete"
    # All posts should use the fallback "..."
    for call in mock_post.call_args_list:
        assert call.args[1] == "..."
