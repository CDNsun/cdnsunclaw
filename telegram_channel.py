import time
import asyncio
from telegram import Update
from telegram.ext import Application, MessageHandler, filters

from debug_utils import ts, truncate

DEBUG = 1

MESSAGE_CHARACTER_LIMIT = 4096

# Translates between Telegram Bot API and CDNsunClaw
class TelegramChannel:
    def __init__(self, token, agent, sessions, allow_user_ids):
        self.token = token   # Telegram bot token from @BotFather
        self.agent = agent   # Agent runtime instance
        self.sessions = sessions # Session manager instance
        self.allow_user_ids = set(allow_user_ids)

    # Start polling Telegram for new messages
    async def start(self):
        # Build the Telegram bot app using the bot token
        app = Application.builder().token(self.token).build()

        # Listen for messages and route them to _on_message
        app.add_handler(MessageHandler(filters.TEXT, self._on_message))

        # Initialize the bot and start checking for new messages
        await app.initialize()
        await app.start()
        await app.updater.start_polling()

        # Keep the bot running forever
        await asyncio.Future()

    # Called every time a user sends a message to the bot
    async def _on_message(self, update: Update, context):
        if not update.effective_user:
            return

        user_id = str(update.effective_user.id)
        if user_id not in self.allow_user_ids:
            if DEBUG:
                chat_id = str(update.effective_chat.id) if update.effective_chat else "unknown"
                user_text = update.message.text if update.message else ""
                print(
                    f"[{ts()}] === Telegram unauthorized user message debug ===\n"
                    f"chat_id: {chat_id}\n"
                    f"user_id: {user_id}\n"
                    f"[{ts()}] === End Telegram unauthorized user message debug ===\n",
                    flush=True,
                )
            return

        # Get the sender's unique chat ID 
        chat_id = str(update.effective_chat.id)

        # Get the text the user sent
        user_text = update.message.text

        # Ignore empty messages
        if not user_text:
            return

        # Debug inbound user text
        if DEBUG:
            print(
                f"[{ts()}] === Telegram user message debug ===\n"
                f"chat_id: {chat_id}\n"
                f"user_id: {user_id}\n"
                f"user_text:\n{truncate(user_text)}\n"
                f"[{ts()}] === End Telegram user message debug ===\n",
                flush=True,
            )

        # Get or create one session per Telegram chat using chat_id as the user identifier
        session_id = self.sessions.get_or_create_session(chat_id, "telegram")

        # Special command: start a fresh conversation
        if user_text.strip() == "/new":
            self.sessions.clear_history(session_id)
            if DEBUG:
                print(
                    f"[{ts()}] === Telegram cleared session history (/new) ===\n"
                    f"chat_id: {chat_id}\n"
                    f"user_id: {user_id}\n"
                    f"session_id: {session_id}\n"
                    f"[{ts()}] === End Telegram cleared session history ===\n",
                    flush=True,
                )
            await update.message.reply_text("The session history has been cleared. How can I help?")
            return

        # Save user message to session history
        self.sessions.add_message(session_id, {
            "role": "user",
            "content": user_text,
            "timestamp": time.time(),
        })

        # Show "typing..." indicator in Telegram chat
        await update.effective_chat.send_action("typing")

        try:
            # Get full conversation history for this user
            history = self.sessions.get_history(session_id)

            full_response = ""

            # Collect each word the agent generates into the full response
            async def on_token(token):
                nonlocal full_response
                full_response += token

            # Refresh typing indicator when the agent uses a tool
            async def on_tool_use(name, input):
                await update.effective_chat.send_action("typing")

            # Run the agent loop 
            await self.agent.run(history, session_id, {
                "on_token": on_token,
                "on_tool_use": on_tool_use,
            })

            # Send reply back to Telegram (split if over MESSAGE_CHARACTER_LIMIT chars due to Telegram's limit)
            if full_response:
                # Debug outbound assistant text
                if DEBUG:
                    print(
                        f"[{ts()}] === Telegram assistant message debug ===\n"
                        f"chat_id: {chat_id}\n"
                        f"user_id: {user_id}\n"
                        f"assistant_text:\n{truncate(full_response)}\n"
                        f"[{ts()}] === End Telegram assistant message debug ===\n",
                        flush=True,
                    )

                for i in range(0, len(full_response), MESSAGE_CHARACTER_LIMIT):
                    await update.message.reply_text(full_response[i:i + MESSAGE_CHARACTER_LIMIT])

            # Save LLM response to session history
            self.sessions.add_message(session_id, {
                "role": "assistant",
                "content": full_response,
                "timestamp": time.time(),
            })

        # Send error message if something goes wrong
        except Exception as e:
            await update.message.reply_text(f"Error: {e}")
