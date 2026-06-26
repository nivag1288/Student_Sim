"""
simulation.py — Simulation state and conversation loop.

State machine lifecycle:
  create_simulation()  →  status="running"
  run_simulation()     →  posts seed + N turns of student messages
  stop_simulation()    →  status="stopped"  (checked before each student's turn)
  run_simulation ends  →  status="complete" | "stopped", transcript saved, removed from _active

Stop-flag pattern:
  run_simulation checks simulation.status before every student turn and before
  every new round. /stopsim sets status="stopped" via stop_simulation(), which
  the running loop picks up on the next iteration — no thread coordination needed
  because everything runs in the same asyncio event loop.

Transcript format (matches Discord_Social_Simulation):
  ^* Name:<name> Personality:<KEY>
  <message text> *^

Public API:
  create_simulation(channel_id, topic, turns)  -> SimulationState
  get_simulation(channel_id)                   -> SimulationState | None
  stop_simulation(channel_id)                  -> bool
  is_running(channel_id)                       -> bool
  build_context(messages)                      -> str
  get_personality_key(student)                 -> str
  sanitize_response(response, student_name)    -> str
  save_transcript(simulation)                  -> str  (file path)
  run_simulation(channel, simulation, students, webhook=None) -> SimulationState
"""

import asyncio
import os
import random
import re
import time
from dataclasses import dataclass, field

import personalities
from ollama_client import OllamaError, generate
from webhook_manager import get_or_create_webhook, post_as_student


CHAT_PROMPT = (
    "You are responding as yourself in a group chat. "
    "Write ONE short reply (1-3 sentences) to the conversation above. "
    "Do NOT write dialogue for anyone else. Do NOT include any names followed by colons. "
    "Do NOT preface your message with your own name. Just say your line."
)

SEED_PROMPT_TEMPLATE = (
    "The group chat topic is: {topic}. "
    "Write ONE short opening message (1-3 sentences) to kick off the conversation. "
    "Do NOT write dialogue for anyone else. Do NOT include any names followed by colons. "
    "Do NOT preface your message with your own name. Just say your line."
)

# Matches lines like "Marcus: ..." or "Jordan: ..." — script-format dialogue bleed
_SCRIPT_LINE = re.compile(r"^[A-Za-z][A-Za-z ]{1,20}:\s")

# Active simulations keyed by channel_id
_active: dict[int, "SimulationState"] = {}

# Reverse lookup: personality string → archetype key name
_PERSONALITY_MAP: dict[str, str] = {
    getattr(personalities, k): k
    for k in dir(personalities)
    if not k.startswith("_") and isinstance(getattr(personalities, k), str)
}


@dataclass
class SimulationState:
    """Holds all mutable state for a single simulation run."""
    id: str
    channel_id: int
    topic: str
    turns: int
    status: str = "running"       # "running" | "stopped" | "complete"
    current_turn: int = 0
    message_count: int = 0
    transcript: str = field(default="")


def create_simulation(channel_id: int, topic: str, turns: int) -> SimulationState:
    """Create, register, and return a new SimulationState for the channel."""
    sim = SimulationState(
        id=f"sim_{int(time.time())}_{channel_id}",
        channel_id=channel_id,
        topic=topic,
        turns=turns,
        transcript=f"=====Transcript Begin=====\nTopic: {topic}\n\n",
    )
    _active[channel_id] = sim
    return sim


def get_simulation(channel_id: int) -> "SimulationState | None":
    """Return the active simulation for a channel, or None if none exists."""
    return _active.get(channel_id)


def stop_simulation(channel_id: int) -> bool:
    """Mark the channel's simulation as stopped. Returns True if one was running."""
    sim = _active.get(channel_id)
    if sim and sim.status == "running":
        sim.status = "stopped"
        return True
    return False


def is_running(channel_id: int) -> bool:
    """Return True if a simulation is actively running in this channel."""
    sim = _active.get(channel_id)
    return sim is not None and sim.status == "running"


def build_context(messages: list) -> str:
    """Format a list of discord.Message objects into a readable context string.

    Oldest messages first. Empty or whitespace-only messages are skipped.
    """
    lines = []
    for msg in messages:
        content = getattr(msg, "content", "") or ""
        if content.strip():
            author = getattr(msg.author, "display_name", None) or getattr(msg.author, "name", "Unknown")
            lines.append(f"{author}: {content}")
    return "\n".join(lines)


def get_personality_key(student: dict) -> str:
    """Return the archetype key name (e.g. 'OVERACHIEVER') for a student."""
    return _PERSONALITY_MAP.get(student.get("personality", ""), "UNKNOWN")


def save_transcript(simulation: SimulationState) -> str:
    """Write the simulation transcript to disk and return the file path."""
    os.makedirs("Transcripts", exist_ok=True)
    path = os.path.join("Transcripts", f"{simulation.id}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(simulation.transcript)
        f.write("\n======TRANSCRIPT COMPLETE======\n")
    return path


def sanitize_response(response: str, student_name: str) -> str:
    """Strip script-format dialogue bleed from an LLM response.

    Small models sometimes generate a full conversation script instead of a
    single character's line. This function keeps only the content that belongs
    to student_name and discards everything from the first other-character line
    onward. If the model prefixed the student's own name ("Alex: hey"), that
    prefix is stripped and the content is kept.

    Returns "..." if nothing survives cleaning.
    """
    lines = response.strip().splitlines()
    kept: list[str] = []
    for line in lines:
        if _SCRIPT_LINE.match(line):
            if line.startswith(f"{student_name}:"):
                kept.append(line[len(student_name) + 1:].strip())
            else:
                break  # another character's dialogue — discard from here
        else:
            kept.append(line)
    cleaned = "\n".join(kept).strip()
    return cleaned if cleaned else "..."


def _format_entry(student: dict, message: str) -> str:
    """Format one student message as a transcript entry."""
    key = get_personality_key(student)
    return f"^* Name:{student['name']} Personality:{key}\n{message} *^\n\n"


async def run_simulation(
    channel,
    simulation: SimulationState,
    students: list,
    webhook=None,
) -> SimulationState:
    """Run the full student chat simulation loop.

    Posts a topic announcement, a seed message from the first student, then
    N turns where every student responds to the growing conversation. Checks
    simulation.status before each student and each new turn — if "stopped",
    exits early. Saves transcript on exit regardless of how it ends.

    Args:
        channel:    discord.TextChannel to post to.
        simulation: SimulationState from create_simulation().
        students:   List of student dicts (from students.py).
        webhook:    Optional pre-created Webhook; created automatically if None.

    Returns:
        The final SimulationState (status "complete" or "stopped").
    """
    try:
        if webhook is None:
            webhook = await get_or_create_webhook(channel)

        await channel.send(f"💬 **Today's topic:** *{simulation.topic}*")

        # Seed: first student opens the conversation
        seed_student = students[0]
        seed_prompt = SEED_PROMPT_TEMPLATE.format(topic=simulation.topic)
        try:
            raw = await generate(seed_student["system_prompt"], seed_prompt)
            seed_response = sanitize_response(raw, seed_student["name"])
        except OllamaError:
            seed_response = "..."

        await post_as_student(
            webhook, seed_response, seed_student["name"], seed_student.get("avatar_url")
        )
        simulation.transcript += _format_entry(seed_student, seed_response)
        simulation.message_count += 1

        # Conversation turns
        for turn in range(1, simulation.turns + 1):
            if simulation.status == "stopped":
                break
            simulation.current_turn = turn

            # Fetch recent channel history for context (oldest first)
            messages: list = []
            async for msg in channel.history(limit=15):
                messages.append(msg)
            messages.reverse()
            context = build_context(messages)

            for student in random.sample(students, len(students)):
                if simulation.status == "stopped":
                    break
                try:
                    raw = await generate(
                        student["system_prompt"], f"{context}\n\n{CHAT_PROMPT}"
                    )
                    response = sanitize_response(raw, student["name"])
                except OllamaError:
                    response = "..."

                await post_as_student(
                    webhook, response, student["name"], student.get("avatar_url")
                )
                simulation.transcript += _format_entry(student, response)
                simulation.message_count += 1
                await asyncio.sleep(0.4)

            await asyncio.sleep(1.5)

        if simulation.status != "stopped":
            simulation.status = "complete"
            await channel.send(
                f"✅ **Sim complete** — {simulation.message_count} messages | "
                f"topic: *{simulation.topic}*"
            )

        save_transcript(simulation)

    finally:
        _active.pop(simulation.channel_id, None)

    return simulation
