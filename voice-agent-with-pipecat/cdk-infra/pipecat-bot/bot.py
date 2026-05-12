"""
Pipecat Bot for Practice Speaking with AgentCore Integration.

Based on: https://github.com/camila-hinojosa-anez/pipecat-nova-sonic-starter
Adapted to use AgentCore Runtime instead of Nova Sonic.

Pipeline: Daily.co → Deepgram STT → AgentCore → Cartesia TTS → Daily.co
"""
import asyncio
import os
import sys
import logging

from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineTask
from pipecat.processors.aggregators.openai_llm_context import OpenAILLMContext
from pipecat.services.cartesia import CartesiaTTSService
from pipecat.services.deepgram import DeepgramSTTService
from pipecat.transports.services.daily import DailyParams, DailyTransport

from agentcore_service import AgentCoreService


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main(
    room_url: str,
    token: str,
    actor_id: str,
    session_id: str,
):
    """
    Run Practice Speaking bot with Pipecat.

    Args:
        room_url: Daily.co room URL
        token: Daily.co room token
        actor_id: User identifier (for AgentCore Memory)
        session_id: Session identifier
    """
    async with DailyTransport(
        room_url,
        token,
        "Practice Speaking Bot",
        DailyParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            vad_enabled=True,
            vad_analyzer=None,  # Use Daily's built-in VAD
            transcription_enabled=False,  # We use Deepgram directly
        ),
    ) as transport:

        # 1. STT: Deepgram (streaming transcription)
        stt = DeepgramSTTService(
            api_key=os.getenv("DEEPGRAM_API_KEY"),
            language="en-US",
        )

        # 2. LLM: AgentCore Runtime
        agentcore = AgentCoreService(
            runtime_arn=os.getenv("AGENTCORE_RUNTIME_ARN"),
            actor_id=actor_id,
            session_id=session_id,
            region=os.getenv("AWS_REGION", "us-east-1"),
        )

        # 3. TTS: Cartesia (low-latency streaming)
        tts = CartesiaTTSService(
            api_key=os.getenv("CARTESIA_API_KEY"),
            voice_id="a0e99841-438c-4a64-b679-ae501e7d6091",  # Barbershop Man
        )

        # Context aggregator (manages conversation context)
        context = OpenAILLMContext()

        # Build pipeline
        pipeline = Pipeline([
            transport.input(),   # Audio from user
            stt,                 # Speech → Text
            context.user(),      # Add to context
            agentcore,           # Text → Response
            tts,                 # Response → Speech
            transport.output(),  # Audio to user
            context.assistant(), # Save response
        ])

        # Create and run task
        task = PipelineTask(pipeline, params=DailyParams())

        @transport.event_handler("on_first_participant_joined")
        async def on_first_participant_joined(transport, participant):
            """Send greeting when user joins."""
            logger.info(f"Participant joined: {participant['id']}")
            await task.queue_frames([
                context.get_context_frame(),
            ])

        @transport.event_handler("on_participant_left")
        async def on_participant_left(transport, participant, reason):
            """Clean up when user leaves."""
            logger.info(f"Participant left: {participant['id']}, reason: {reason}")

        runner = PipelineRunner()
        await runner.run(task)


if __name__ == "__main__":
    # Get configuration from environment
    room_url = os.getenv("DAILY_ROOM_URL")
    token = os.getenv("DAILY_TOKEN")
    actor_id = os.getenv("ACTOR_ID", "test-user")
    session_id = os.getenv("SESSION_ID", "test-session")

    if not room_url:
        logger.error("DAILY_ROOM_URL not set")
        sys.exit(1)

    # Run bot
    asyncio.run(main(room_url, token, actor_id, session_id))
