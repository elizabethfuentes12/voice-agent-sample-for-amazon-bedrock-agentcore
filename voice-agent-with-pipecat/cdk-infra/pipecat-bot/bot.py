"""
Pipecat Bot for Practice Speaking with AgentCore Integration.

Pipeline: Audio → STT (Transcribe) → AgentCore → TTS (ElevenLabs) → Audio
"""
import asyncio
import os
import logging
from typing import Optional

from aiohttp import web
import aiohttp_cors

from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineTask
from pipecat.frames.frames import (
    EndFrame,
    TextFrame,
    AudioRawFrame,
)
from pipecat.services.aws import AWSTranscribeSTTService
from pipecat.services.elevenlabs import ElevenLabsTTSService
from pipecat.transports.services.daily import DailyParams, DailyTransport

from agentcore_service import AgentCoreService


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PracticeSpeakingBot:
    """Voice agent bot with modular pipeline."""

    def __init__(
        self,
        agentcore_runtime_arn: str,
        aws_region: str = "us-east-1",
        elevenlabs_api_key: Optional[str] = None,
    ):
        self.agentcore_runtime_arn = agentcore_runtime_arn
        self.aws_region = aws_region
        self.elevenlabs_api_key = elevenlabs_api_key or os.getenv("ELEVENLABS_API_KEY")

        if not self.elevenlabs_api_key:
            logger.warning("ELEVENLABS_API_KEY not set - TTS will fail")

    async def create_pipeline(
        self,
        transport: DailyTransport,
        actor_id: str,
        session_id: str,
    ) -> Pipeline:
        """
        Create Pipecat pipeline for voice conversation.

        Pipeline flow:
        Audio Input → STT → AgentCore → TTS → Audio Output
        """
        # 1. STT: Amazon Transcribe (streaming)
        stt = AWSTranscribeSTTService(
            region=self.aws_region,
            language_code="en-US",
        )

        # 2. LLM: AgentCore Runtime
        agentcore = AgentCoreService(
            runtime_arn=self.agentcore_runtime_arn,
            actor_id=actor_id,
            session_id=session_id,
            region=self.aws_region,
        )

        # 3. TTS: ElevenLabs (streaming)
        tts = ElevenLabsTTSService(
            api_key=self.elevenlabs_api_key,
            voice_id="21m00Tcm4TlvDq8ikWAM",  # Rachel voice
            model="eleven_turbo_v2",
        )

        # Build pipeline
        pipeline = Pipeline([
            transport.input(),   # Audio from user
            stt,                 # Speech → Text
            agentcore,           # Text → Response
            tts,                 # Response → Speech
            transport.output(),  # Audio to user
        ])

        return pipeline

    async def run_session(
        self,
        room_url: str,
        actor_id: str,
        session_id: str,
    ):
        """Run a voice conversation session."""
        logger.info(f"Starting session: actor={actor_id}, session={session_id}")

        async with DailyTransport(
            room_url,
            None,  # No token required for public rooms
            "Practice Speaking Bot",
            DailyParams(
                audio_in_enabled=True,
                audio_out_enabled=True,
                vad_enabled=True,  # Voice Activity Detection
                vad_analyzer=None,  # Use Daily's built-in VAD
            ),
        ) as transport:
            # Create pipeline
            pipeline = await self.create_pipeline(transport, actor_id, session_id)

            # Create task
            task = PipelineTask(pipeline)

            # Run until completion
            await task.run()

        logger.info(f"Session ended: {session_id}")


# HTTP server for WebSocket connections
app = web.Application()


async def health_check(request):
    """Health check endpoint."""
    return web.Response(text="OK")


async def websocket_handler(request):
    """WebSocket endpoint for voice sessions."""
    ws = web.WebSocketResponse()
    await ws.prepare(request)

    # Get session parameters
    actor_id = request.query.get("actor_id")
    session_id = request.query.get("session_id")

    if not actor_id or not session_id:
        await ws.send_json({
            "error": "Missing actor_id or session_id"
        })
        await ws.close()
        return ws

    # Get Daily room URL from query (frontend creates room)
    room_url = request.query.get("room_url")
    if not room_url:
        await ws.send_json({
            "error": "Missing room_url"
        })
        await ws.close()
        return ws

    # Initialize bot
    bot = PracticeSpeakingBot(
        agentcore_runtime_arn=os.getenv("AGENTCORE_RUNTIME_ARN"),
        aws_region=os.getenv("AWS_REGION", "us-east-1"),
    )

    try:
        # Send ready signal
        await ws.send_json({"status": "ready"})

        # Run session
        await bot.run_session(room_url, actor_id, session_id)

        # Send complete signal
        await ws.send_json({"status": "complete"})

    except Exception as e:
        logger.error(f"Session error: {str(e)}", exc_info=True)
        await ws.send_json({"error": str(e)})

    finally:
        await ws.close()

    return ws


# Configure routes
app.router.add_get("/health", health_check)
app.router.add_get("/ws", websocket_handler)

# Configure CORS
cors = aiohttp_cors.setup(app, defaults={
    "*": aiohttp_cors.ResourceOptions(
        allow_credentials=True,
        expose_headers="*",
        allow_headers="*",
    )
})

# Apply CORS to all routes
for route in list(app.router.routes()):
    cors.add(route)


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    logger.info(f"Starting Pipecat bot on port {port}")
    web.run_app(app, host="0.0.0.0", port=port)
