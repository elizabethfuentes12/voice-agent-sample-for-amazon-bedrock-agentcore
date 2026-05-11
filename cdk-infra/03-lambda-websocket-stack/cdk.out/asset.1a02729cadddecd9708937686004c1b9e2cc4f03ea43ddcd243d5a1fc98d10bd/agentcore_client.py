"""
AgentCore Runtime client for Lambda invocation.
"""
import boto3
import json
import logging

logger = logging.getLogger(__name__)


def invoke_agentcore(
    runtime_arn: str,
    actor_id: str,
    session_id: str,
    prompt: str,
    story_context: dict = None,
    region: str = "us-east-1"
) -> str:
    """
    Invoke AgentCore Runtime with user prompt.

    Args:
        runtime_arn: AgentCore Runtime ARN
        actor_id: User identifier (Cognito sub)
        session_id: Conversation session ID
        prompt: User message text
        story_context: Optional story metadata (title, author, content)
        region: AWS region

    Returns:
        Agent response text
    """
    client = boto3.client('bedrock-agentcore', region_name=region)

    payload = {
        "prompt": prompt,
        "actor_id": actor_id,
    }

    if story_context:
        payload["story_context"] = story_context

    logger.info(f"Invoking AgentCore: actor={actor_id}, session={session_id}")

    try:
        response = client.invoke_agent_runtime(
            agentRuntimeArn=runtime_arn,
            runtimeSessionId=session_id,
            contentType="application/json",
            payload=json.dumps(payload)
        )

        body = response['response'].read().decode('utf-8')
        result = json.loads(body)

        return result.get('result', '')

    except Exception as e:
        logger.error(f"AgentCore invocation failed: {str(e)}")
        raise
