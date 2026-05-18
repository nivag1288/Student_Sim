"""
config.py — Loads environment variables for the Student Sim bot.

Required env vars:
  DISCORD_TOKEN  — Bot token from Discord Developer Portal
  APP_ID         — Application ID from Discord Developer Portal

Optional env vars (have sensible defaults):
  OLLAMA_URL     — Full URL to Ollama generate endpoint (default: http://localhost:11434/api/generate)
  OLLAMA_MODEL   — Model name to use (default: gemma3:1b)
"""

import os
from dotenv import load_dotenv

load_dotenv()


def _require(key: str) -> str:
    """Raise at startup if a required env var is missing."""
    value = os.getenv(key)
    if not value:
        raise EnvironmentError(f"Missing required environment variable: {key}")
    return value


DISCORD_TOKEN: str = _require("DISCORD_TOKEN")
APP_ID: str = _require("APP_ID")

OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "gemma3:1b")
