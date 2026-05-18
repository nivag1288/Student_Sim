# Student Sim

A Discord bot that simulates a realistic student group chat for testing chat analysis tools. Student bots each have distinct personalities and appear as separate Discord users (via webhooks). A `/startsim` command kicks off a conversation around a randomly chosen topic; `/stopsim` ends it early.

---

## Prerequisites

- Python 3.11+
- [Discord bot token](https://discord.com/developers/applications) with **Message Content Intent** enabled
- [Ollama](https://ollama.com) running locally with `gemma3:1b` pulled (`ollama pull gemma3:1b`)

---

## Setup

```bash
# 1. Clone the repo
git clone https://github.com/nivag1288/Student_Sim.git
cd Student_Sim

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env and fill in DISCORD_TOKEN and APP_ID
```

---

## Discord Bot Setup

1. Go to [discord.com/developers/applications](https://discord.com/developers/applications) and create a new application.
2. Under **Bot**, enable **Message Content Intent** and **Server Members Intent**.
3. Copy the bot token into `DISCORD_TOKEN` in your `.env`.
4. Copy the Application ID into `APP_ID`.
5. Invite the bot to your server with these permissions: `Send Messages`, `Manage Webhooks`, `Read Message History`.

---

## Running

```bash
python main.py
```

The bot will connect to Discord and sync slash commands on startup. Commands are available immediately in any channel the bot has access to.

---

## Commands

| Command | Description |
|---|---|
| `/startsim [turns]` | Start a simulation. `turns` options: 3, 5 (default), 8, 12 |
| `/stopsim` | Stop the currently running simulation in this channel |

---

## Configuration

All configuration is via environment variables in `.env`:

| Variable | Required | Default | Description |
|---|---|---|---|
| `DISCORD_TOKEN` | Yes | — | Bot token from Discord Developer Portal |
| `APP_ID` | Yes | — | Application ID from Discord Developer Portal |
| `OLLAMA_URL` | No | `http://localhost:11434/api/generate` | Ollama generate endpoint |
| `OLLAMA_MODEL` | No | `gemma3:1b` | Model to use for student responses |

---

## Project Structure

```
Student_Sim/
├── main.py              # Bot entry point
├── commands.py          # Slash command definitions (/startsim, /stopsim)
├── simulation.py        # Simulation state and conversation loop
├── personalities.py     # 10 student personality prompt templates
├── students.py          # 12 student bot definitions
├── topics.py            # Discussion topic list
├── webhook_manager.py   # Webhook creation and persona posting
├── ollama_client.py     # Ollama LLM integration
├── config.py            # Environment variable loading
├── requirements.txt
└── tests/               # pytest test suite (≥70% coverage per phase)
```

---

## Transcripts

After each simulation completes, a transcript is saved to `./Transcripts/<sim_id>.txt` in the format used by Discord_Social_Simulation:

```
^* Name:Alex Personality:OVERACHIEVER
<message content> *^
```
