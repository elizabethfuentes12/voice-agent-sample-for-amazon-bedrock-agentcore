"""
Minimal Practice Speaking Agent for debugging.
"""
import os
import logging

from bedrock_agentcore import BedrockAgentCoreApp
from strands import Agent
from strands.models import BedrockModel

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

MODEL_ID = os.getenv("MODEL_ID", "us.anthropic.claude-sonnet-4-20250514-v1:0")

SYSTEM_PROMPT = """You are a helpful English teacher. Help students practice English conversation."""

app = BedrockAgentCoreApp()

_agent = None


def get_or_create_agent():
    """Get or create a simple Strands agent."""
    global _agent

    if _agent is not None:
        return _agent

    _agent = Agent(
        model=BedrockModel(model_id=MODEL_ID),
        system_prompt=SYSTEM_PROMPT,
        tools=[],
    )
    logger.info("Agent created: model=%s", MODEL_ID)

    return _agent


@app.entrypoint
def invoke(payload, context=None):
    """Handle incoming requests."""
    user_message = payload.get("prompt", "")

    logger.info("invoke: received message")

    agent = get_or_create_agent()
    result = agent(user_message)

    return {"result": str(result)}


if __name__ == "__main__":
    app.run()
