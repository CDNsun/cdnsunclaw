import asyncio
import json
import os
from dotenv import load_dotenv

from session_manager import SessionManager
from skill_loader import SkillLoader
from agent_runtime import AgentRuntime
from telegram_channel import TelegramChannel

# Load environment variables
load_dotenv()

async def main():
    print("CDNsunClaw starting up...")
    
    # Create the Session manager 
    sessions = SessionManager()

    # Load all Skills
    skills = SkillLoader()
    skills.load_from_directory(os.path.join(os.path.dirname(__file__), "skills"))

    # Create the agent runtime with model and API key
    agent = AgentRuntime(
        model=os.getenv("MODEL_NAME"),
        api_key=os.getenv("OPENAI_API_KEY"),
        skills=skills
    )

    allow_user_ids = json.loads(os.getenv("TELEGRAM_ALLOW_USER_IDS", "[]"))

    # Create the Telegram channel and connect it to the agent and sessions
    telegram = TelegramChannel(
        token = os.getenv("TELEGRAM_BOT_TOKEN"),
        agent = agent,
        sessions = sessions,
        allow_user_ids = allow_user_ids,
    )

    print("\nCDNsunClaw is running on Telegram.")
    print("\nGo CLAW! 🦞🦞🦞")

    # Start the Telegram bot 
    await telegram.start()

if __name__ == "__main__":
    asyncio.run(main())