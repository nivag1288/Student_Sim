"""
ollama_client.py — Ollama LLM integration.

Single public function: generate(system_prompt, prompt) -> str

Posts to the local Ollama REST API and returns the model's response text.
Raises OllamaError on HTTP errors, connection failures, or timeouts so
callers can handle gracefully without crashing the simulation loop.

Configuration (via config.py / .env):
  OLLAMA_URL    — Full URL to the generate endpoint (default: http://localhost:11434/api/generate)
  OLLAMA_MODEL  — Model name (default: gemma3:1b)
"""

import asyncio
import aiohttp

from config import OLLAMA_URL, OLLAMA_MODEL


class OllamaError(Exception):
    """Raised when an Ollama API call fails, times out, or returns a non-200 status."""


async def generate(system_prompt: str, prompt: str) -> str:
    """Generate a response from the configured Ollama model.

    Args:
        system_prompt: System context that shapes the model's persona/behavior.
        prompt: The conversation context or instruction for this specific call.

    Returns:
        The model's response string.

    Raises:
        OllamaError: On HTTP error status, connection failure, or timeout.
    """
    payload = {
        "model": OLLAMA_MODEL,
        "system": system_prompt,
        "prompt": prompt,
        "stream": False,
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                OLLAMA_URL,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                if resp.status != 200:
                    raise OllamaError(f"Ollama returned HTTP {resp.status}")
                data = await resp.json()
                return data["response"]
    except aiohttp.ClientError as exc:
        raise OllamaError(f"Ollama request failed: {exc}") from exc
    except asyncio.TimeoutError as exc:
        raise OllamaError("Ollama request timed out") from exc
