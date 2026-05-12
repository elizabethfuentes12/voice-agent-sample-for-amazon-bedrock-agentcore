"""
Minimal working Pipecat Bot for Practice Speaking.

This is a simplified version that demonstrates AgentCore integration.
For production, use the full pipeline with Whisper STT and Coqui TTS.
"""
import asyncio
import os
import sys
import logging
import boto3
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AgentCoreClient:
    """Simple AgentCore client for testing."""

    def __init__(self, runtime_arn: str, region: str = "us-east-1"):
        self.runtime_arn = runtime_arn
        self.client = boto3.client('bedrock-agentcore', region_name=region)

    def invoke(self, prompt: str, actor_id: str, session_id: str) -> str:
        """Invoke AgentCore with a prompt."""
        try:
            # Ensure session_id is at least 33 characters
            if len(session_id) < 33:
                session_id = session_id + "-" + "0" * (33 - len(session_id) - 1)

            # Payload must be bytes
            payload_dict = {
                "prompt": prompt,
                "actor_id": actor_id,
            }
            payload_bytes = json.dumps(payload_dict).encode('utf-8')

            response = self.client.invoke_agent_runtime(
                agentRuntimeArn=self.runtime_arn,
                runtimeSessionId=session_id,
                contentType="application/json",
                payload=payload_bytes
            )

            body = response['response'].read().decode('utf-8')
            result = json.loads(body)
            return result.get('result', 'No response from agent')

        except Exception as e:
            logger.error(f"AgentCore error: {e}")
            return f"Error: {str(e)}"


async def main():
    """Test AgentCore integration."""
    # Get configuration
    runtime_arn = os.getenv("AGENTCORE_RUNTIME_ARN")
    actor_id = os.getenv("ACTOR_ID", "test-user-001")
    session_id = os.getenv("SESSION_ID", "test-session-001")
    region = os.getenv("AWS_REGION", "us-east-1")

    if not runtime_arn:
        logger.error("❌ AGENTCORE_RUNTIME_ARN not set")
        sys.exit(1)

    logger.info("=== Pipecat Bot - AgentCore Test ===")
    logger.info(f"Runtime ARN: {runtime_arn[:50]}...")
    logger.info(f"Actor ID: {actor_id}")
    logger.info(f"Session ID: {session_id}")
    logger.info("")

    # Create client
    client = AgentCoreClient(runtime_arn, region)

    # Test messages
    test_messages = [
        "Hello, my name is John and I want to practice English.",
        "Can you help me with pronunciation?",
        "How do you say 'dangerous'?",
    ]

    for i, message in enumerate(test_messages, 1):
        logger.info(f"[{i}] User: {message}")

        # Call AgentCore
        response = await asyncio.to_thread(
            client.invoke,
            message,
            actor_id,
            session_id
        )

        logger.info(f"[{i}] Agent: {response}")
        logger.info("")

        await asyncio.sleep(1)

    logger.info("✅ Test complete!")
    logger.info("")
    logger.info("Next steps:")
    logger.info("1. Install portaudio: brew install portaudio")
    logger.info("2. Install full dependencies with Whisper + Coqui TTS")
    logger.info("3. Run full bot.py with Daily.co integration")


if __name__ == "__main__":
    asyncio.run(main())
