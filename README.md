# CDNsunClaw

The smallest and simplest **tool-using AI agent** for educational purposes written in Python. It uses **OpenAI’s Responses API**, communicates over Telegram, keeps **per-chat conversation history** in `SESSIONS.json`, and loads **skills** from the `skills/` folder (each skill is `SKILL.md` + `handler.py`).

## Features

- **Telegram** (polling via `python-telegram-bot`) - one session per chat.
- **Telegram allowlist** - only configured Telegram user IDs can talk to the bot.
- **Agent loop** - up to 5 tool rounds (`MAX_TOOL_ROUNDS` in `agent_runtime.py`).
- **Tool calling** - skills expose tools, the model can call tools (OpenAI function calling).
- **System prompt** - built from `SOUL.md`, skill descriptions, and current UTC time (`context_builder.py`).
- **Persistence** - per-chat history stored in `SESSIONS.json` (`session_manager.py`).

## Requirements

- Python 3.12+ recommended.
- Packages: `httpx`, `python-dotenv`, `python-telegram-bot`.

Install:

```bash
pip install -U httpx python-dotenv python-telegram-bot
```

## Configuration

Create a `.env` in the project root (don’t commit it):

| Variable | Purpose |
|----------|---------|
| `TELEGRAM_BOT_TOKEN` | From [@BotFather](https://t.me/BotFather) |
| `TELEGRAM_ALLOW_USER_IDS` | JSON array of Telegram user IDs allowed to use the bot **as strings**, for example `["123456789", "987654321"]` |
| `OPENAI_API_KEY` | OpenAI API key |
| `MODEL_NAME` | Model id (for example `gpt-5.5`) |

Example:

```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_ALLOW_USER_IDS=["123456789", "987654321"]
OPENAI_API_KEY=your_openai_api_key_here
MODEL_NAME=gpt-5.5
```

If `TELEGRAM_ALLOW_USER_IDS` is missing or `[]`, nobody is allowed to message the bot.

## Run

```bash
python main.py
```

You should see startup logs and “CDNsunClaw is running on Telegram.” The process polls Telegram until you stop it.

## Skills

Each subdirectory under `skills/` that contains both **`SKILL.md`** and **`handler.py`** is loaded.

- `SKILL.md` uses frontmatter with `name:` and `description:`.
- `handler.py` defines:
  - a `tools` list (each tool is `{name, description, parameters}`)
  - `async def execute(tool_name, tool_input, context)`
- `context` currently includes `session_id`.

Included example skill(s):

- **datetime** - provides the `get_current_time` tool.

## Customization

- Edit **`SOUL.md`** for personality and high-level rules.
- Add skills under **`skills/`**, restart the bot to reload.

## Security notes

- Keep **bot token** and **API key** secret.
- `SESSIONS.json` may contain personal data (chat history).

## Project layout

| Path | Role |
|------|------|
| `main.py` | Entry point, sessions, skills, agent runtime, Telegram channel |
| `agent_runtime.py` | OpenAI tool loop and HTTP client |
| `context_builder.py` | System prompt assembly |
| `telegram_channel.py` | Telegram polling, allowlist check, message handling |
| `skill_loader.py` | Skill discovery and tool dispatch |
| `session_manager.py` | Per-chat history in `SESSIONS.json` |
| `debug_utils.py` | Logging helpers |
| `skills/` | Skill packages |

## Notes

This project is derived from [Tiny-OpenClaw](https://github.com/ashishbamania/Tiny-OpenClaw). 
Go CLAW! 🦞🦞🦞
