"""
Pipecat Bot - Local Development Version
Run locally for testing AgentCore with FREE Whisper + Coqui TTS

Based on: https://github.com/camila-hinojosa-anez/pipecat-nova-sonic-starter

Usage:
    python bot.py

Then open: http://localhost:7860 in your browser
"""
import asyncio
import os
import sys
import logging
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent / "cdk-infra" / "pipecat-bot"))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Main entry point for local Pipecat bot."""
    from bot_minimal import AgentCoreClient

    # Check environment
    runtime_arn = os.getenv("AGENTCORE_RUNTIME_ARN")
    if not runtime_arn:
        logger.info("Getting AgentCore Runtime ARN from AWS SSM...")
        try:
            import boto3
            ssm = boto3.client('ssm', region_name='us-east-1')
            response = ssm.get_parameter(Name='/practice-speaking-v2/agentcore/runtime-arn')
            runtime_arn = response['Parameter']['Value']
            logger.info(f"✅ Retrieved ARN: {runtime_arn[:50]}...")
        except Exception as e:
            logger.error(f"❌ Could not get AgentCore Runtime ARN: {e}")
            logger.error("\nPlease set it manually:")
            logger.error("  export AGENTCORE_RUNTIME_ARN=$(aws ssm get-parameter --name /practice-speaking-v2/agentcore/runtime-arn --query 'Parameter.Value' --output text)")
            sys.exit(1)

    actor_id = os.getenv("ACTOR_ID", "local-test-user")
    session_id = os.getenv("SESSION_ID", f"local-session-{os.getpid()}")

    logger.info("\n" + "="*60)
    logger.info("🎙️  Pipecat Bot - Local Development Mode")
    logger.info("="*60)
    logger.info("")
    logger.info("📍 Mode: Local (for development/testing)")
    logger.info("🤖 Agent: AgentCore English Tutor")
    logger.info("💾 Memory: Persistent across sessions")
    logger.info("📚 KB: Story catalog available")
    logger.info("")
    logger.info(f"👤 Actor ID: {actor_id}")
    logger.info(f"📝 Session ID: {session_id}")
    logger.info("")
    logger.info("="*60)
    logger.info("")

    # Test AgentCore connection
    logger.info("Testing AgentCore connection...")
    agentcore = AgentCoreClient(runtime_arn, "us-east-1")

    # Invoke synchronously (bot_minimal has sync invoke)
    import asyncio
    test_response = await asyncio.to_thread(
        agentcore.invoke,
        "Hello, I'm testing the local Pipecat bot",
        actor_id,
        session_id
    )

    logger.info("✅ AgentCore connected!")
    logger.info(f"Test response: {test_response[:100]}...")
    logger.info("")
    logger.info("="*60)
    logger.info("")
    logger.info("🎯 NEXT STEPS:")
    logger.info("")
    logger.info("For full Pipecat pipeline with audio:")
    logger.info("1. Install dependencies:")
    logger.info("   brew install portaudio ffmpeg  # macOS")
    logger.info("   cd cdk-infra/pipecat-bot")
    logger.info("   pip install -r requirements.txt")
    logger.info("")
    logger.info("2. Get Daily.co room:")
    logger.info("   - Sign up at https://dashboard.daily.co/")
    logger.info("   - Create a room")
    logger.info("")
    logger.info("3. Run full bot:")
    logger.info("   export DAILY_ROOM_URL='https://your-domain.daily.co/room'")
    logger.info("   python cdk-infra/pipecat-bot/bot_working.py")
    logger.info("")
    logger.info("="*60)
    logger.info("")
    logger.info("📖 For production deployment, use Nova Sonic version:")
    logger.info("   cd ../voice-agent-with-nova-sonic/cdk-infra")
    logger.info("   cdk deploy --all")
    logger.info("")


if __name__ == "__main__":
    asyncio.run(main())
