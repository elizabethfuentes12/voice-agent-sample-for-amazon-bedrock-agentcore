"""
Simplified Pipecat Bot for Practice Speaking with AgentCore Integration.

Pipeline: Daily.co → Whisper STT → AgentCore → Coqui TTS → Daily.co
"""
import asyncio
import os
import sys
import logging

from daily import Daily, CallClient, EventHandler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PracticeSpeakingBot(EventHandler):
    """Simple Daily.co bot that echoes back audio."""

    def __init__(self, room_url: str, token: str = None):
        self.room_url = room_url
        self.token = token
        self.client = None

    async def run(self):
        """Start the bot and join the room."""
        try:
            # Initialize Daily
            Daily.init()

            # Create client
            self.client = CallClient(event_handler=self)

            # Join room
            logger.info(f"Joining room: {self.room_url}")
            await self.client.join(self.room_url, self.token)

            logger.info("✅ Bot joined room successfully!")
            logger.info(f"Open this URL in your browser: {self.room_url}")

            # Keep running
            while True:
                await asyncio.sleep(1)

        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
        except Exception as e:
            logger.error(f"Bot error: {e}", exc_info=True)
        finally:
            if self.client:
                await self.client.leave()
                self.client.release()

    def on_participant_joined(self, participant):
        """Called when a participant joins."""
        logger.info(f"✅ Participant joined: {participant['id']}")

    def on_participant_left(self, participant, reason):
        """Called when a participant leaves."""
        logger.info(f"❌ Participant left: {participant['id']}, reason: {reason}")

    def on_audio_data(self, participant_id, audio_data):
        """Called when audio data is received."""
        logger.debug(f"📢 Audio received from {participant_id}")


async def main():
    """Run Practice Speaking bot."""
    room_url = os.getenv("DAILY_ROOM_URL")
    token = os.getenv("DAILY_TOKEN")

    if not room_url:
        logger.error("❌ DAILY_ROOM_URL not set")
        logger.error("Run: export DAILY_ROOM_URL='https://your-domain.daily.co/your-room'")
        sys.exit(1)

    bot = PracticeSpeakingBot(room_url, token)
    await bot.run()


if __name__ == "__main__":
    asyncio.run(main())
