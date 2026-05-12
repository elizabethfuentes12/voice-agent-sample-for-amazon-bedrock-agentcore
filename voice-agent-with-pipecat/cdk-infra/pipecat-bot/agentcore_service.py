"""
AgentCore Service for Pipecat Pipeline.

Integrates Amazon Bedrock AgentCore Runtime as a Pipecat service.
"""
import asyncio
import logging
from typing import AsyncGenerator

import boto3

from pipecat.frames.frames import Frame, TextFrame
from pipecat.services.ai_services import LLMService


logger = logging.getLogger(__name__)


class AgentCoreService(LLMService):
    """
    Pipecat LLM service that invokes Amazon Bedrock AgentCore Runtime.

    Converts text input to AgentCore invocation and returns agent response.
    """

    def __init__(
        self,
        runtime_arn: str,
        actor_id: str,
        session_id: str,
        region: str = "us-east-1",
    ):
        super().__init__()
        self.runtime_arn = runtime_arn
        self.actor_id = actor_id
        self.session_id = session_id
        self.region = region

        # Initialize AWS client
        self.client = boto3.client('bedrock-agentcore', region_name=region)

        logger.info(
            f"Initialized AgentCore service: "
            f"runtime={runtime_arn}, actor={actor_id}, session={session_id}"
        )

    async def process_frame(self, frame: Frame) -> AsyncGenerator[Frame, None]:
        """
        Process incoming frame and invoke AgentCore.

        Args:
            frame: Input frame (typically TextFrame with user transcript)

        Yields:
            TextFrame with agent response
        """
        if not isinstance(frame, TextFrame):
            yield frame
            return

        user_message = frame.text
        if not user_message or not user_message.strip():
            yield frame
            return

        logger.info(f"Processing user message: {user_message[:100]}...")

        try:
            # Invoke AgentCore Runtime
            response = await asyncio.to_thread(
                self._invoke_agentcore,
                user_message
            )

            # Return agent response as TextFrame
            if response:
                logger.info(f"Agent response: {response[:100]}...")
                yield TextFrame(text=response)
            else:
                logger.warning("Empty response from AgentCore")
                yield TextFrame(text="I'm sorry, I didn't catch that. Could you repeat?")

        except Exception as e:
            logger.error(f"AgentCore invocation failed: {str(e)}", exc_info=True)
            yield TextFrame(
                text="I'm having trouble understanding right now. Let's try again."
            )

    def _invoke_agentcore(self, prompt: str) -> str:
        """
        Invoke AgentCore Runtime synchronously.

        Args:
            prompt: User message text

        Returns:
            Agent response text
        """
        try:
            response = self.client.invoke_agent_runtime(
                agentRuntimeArn=self.runtime_arn,
                runtimeSessionId=self.session_id,
                contentType="application/json",
                payload={
                    "prompt": prompt,
                    "actor_id": self.actor_id,
                }
            )

            # Parse response
            body = response['response'].read().decode('utf-8')
            import json
            result = json.loads(body)

            return result.get('result', '')

        except Exception as e:
            logger.error(f"AgentCore invocation error: {str(e)}")
            raise
