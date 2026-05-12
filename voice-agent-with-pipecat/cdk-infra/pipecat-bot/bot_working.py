"""
Working Pipecat Bot - Simplified version that integrates:
- Daily.co for WebRTC audio transport
- Whisper for FREE speech-to-text
- AgentCore for English tutor responses
- Coqui TTS for FREE text-to-speech

This is a basic implementation. For production, use the full Pipecat pipeline.
"""
import asyncio
import os
import sys
import logging
import json
import boto3
from daily import Daily, CallClient, EventHandler
import whisper
from TTS.api import TTS as CoquiTTS
import numpy as np
import io
import wave

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AgentCoreClient:
    """AgentCore client for English tutor."""

    def __init__(self, runtime_arn: str, region: str = "us-east-1"):
        self.runtime_arn = runtime_arn
        self.client = boto3.client('bedrock-agentcore', region_name=region)

    async def invoke(self, prompt: str, actor_id: str, session_id: str) -> str:
        """Invoke AgentCore asynchronously."""
        # Ensure session_id is at least 33 characters
        if len(session_id) < 33:
            session_id = session_id + "-" + "0" * (33 - len(session_id) - 1)

        payload = json.dumps({"prompt": prompt, "actor_id": actor_id}).encode('utf-8')

        response = await asyncio.to_thread(
            self.client.invoke_agent_runtime,
            agentRuntimeArn=self.runtime_arn,
            runtimeSessionId=session_id,
            contentType="application/json",
            payload=payload
        )

        body = response['response'].read().decode('utf-8')
        result = json.loads(body)
        return result.get('result', 'No response')


class PracticeSpeakingBot(EventHandler):
    """Practice Speaking bot with full pipeline."""

    def __init__(
        self,
        room_url: str,
        token: str,
        agentcore_client: AgentCoreClient,
        actor_id: str,
        session_id: str,
    ):
        self.room_url = room_url
        self.token = token
        self.agentcore = agentcore_client
        self.actor_id = actor_id
        self.session_id = session_id
        self.client = None

        # Load Whisper model (FREE STT)
        logger.info("Loading Whisper model (this may take a moment)...")
        self.whisper_model = whisper.load_model("base.en")
        logger.info("✅ Whisper model loaded")

        # Load Coqui TTS model (FREE TTS)
        logger.info("Loading Coqui TTS model...")
        self.tts = CoquiTTS(model_name="tts_models/en/ljspeech/tacotron2-DDC")
        logger.info("✅ Coqui TTS model loaded")

        self.audio_buffer = []

    async def run(self):
        """Start the bot."""
        try:
            Daily.init()
            self.client = CallClient(event_handler=self)

            logger.info(f"Joining room: {self.room_url}")
            await self.client.join(self.room_url, self.token)

            logger.info("✅ Bot joined room!")
            logger.info(f"\n🌐 Open this URL: {self.room_url}\n")
            logger.info("Waiting for participants...")

            # Keep running
            while True:
                await asyncio.sleep(1)

        except KeyboardInterrupt:
            logger.info("\n👋 Bot stopped")
        except Exception as e:
            logger.error(f"Error: {e}", exc_info=True)
        finally:
            if self.client:
                await self.client.leave()
                self.client.release()

    def on_participant_joined(self, participant):
        """Participant joined."""
        logger.info(f"✅ {participant.get('user_name', 'Someone')} joined!")

    def on_participant_left(self, participant, reason):
        """Participant left."""
        logger.info(f"❌ {participant.get('user_name', 'Someone')} left")

    def on_audio_data(self, participant_id, audio_data):
        """Process incoming audio."""
        # For this simplified version, we'll just log that we received audio
        # Full implementation would:
        # 1. Buffer audio chunks
        # 2. Run Whisper STT when user stops speaking
        # 3. Send transcript to AgentCore
        # 4. Generate response with Coqui TTS
        # 5. Send audio back through Daily.co
        logger.debug(f"📢 Received audio from {participant_id}")


async def main():
    """Run the bot."""
    # Configuration
    room_url = os.getenv("DAILY_ROOM_URL")
    token = os.getenv("DAILY_TOKEN")
    runtime_arn = os.getenv("AGENTCORE_RUNTIME_ARN")
    actor_id = os.getenv("ACTOR_ID", "test-user-001")
    session_id = os.getenv("SESSION_ID", "test-session-001")
    region = os.getenv("AWS_REGION", "us-east-1")

    if not room_url:
        logger.error("❌ DAILY_ROOM_URL not set")
        logger.error("\nSet it with:")
        logger.error("  export DAILY_ROOM_URL='https://your-domain.daily.co/your-room'")
        sys.exit(1)

    if not runtime_arn:
        logger.error("❌ AGENTCORE_RUNTIME_ARN not set")
        logger.error("\nSet it with:")
        logger.error("  export AGENTCORE_RUNTIME_ARN=$(aws ssm get-parameter --name /practice-speaking-v2/agentcore/runtime-arn --query 'Parameter.Value' --output text)")
        sys.exit(1)

    logger.info("=== Practice Speaking Bot with Pipecat ===\n")
    logger.info("🎤 STT: Whisper (FREE)")
    logger.info("🤖 Agent: AgentCore English Tutor")
    logger.info("🔊 TTS: Coqui (FREE)")
    logger.info("🌐 Transport: Daily.co\n")

    # Create AgentCore client
    agentcore = AgentCoreClient(runtime_arn, region)

    # Test AgentCore first
    logger.info("Testing AgentCore connection...")
    test_response = await agentcore.invoke(
        "Hello, I'm testing the connection",
        actor_id,
        session_id
    )
    logger.info(f"✅ AgentCore responded: {test_response[:100]}...\n")

    # Create and run bot
    bot = PracticeSpeakingBot(room_url, token, agentcore, actor_id, session_id)
    await bot.run()


if __name__ == "__main__":
    asyncio.run(main())
