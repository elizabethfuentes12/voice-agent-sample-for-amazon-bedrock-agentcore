"""
Simple Lambda handler with Response Streaming for testing.

This is a simplified version for testing the streaming architecture.
Full Nova Sonic S2S integration requires the workshop SDK.
"""
import json
import logging
from typing import Any, Iterator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def lambda_handler(event: dict, context: Any) -> dict:
    """
    Simple Lambda handler with response streaming.

    Event format:
    {
        "body": "{...json...}"
    }
    """
    try:
        # Parse request body
        if isinstance(event.get('body'), str):
            body = json.loads(event['body'])
        else:
            body = event

        logger.info(f"Request: {json.dumps(body, default=str)[:200]}")

        # Extract parameters
        actor_id = body.get('actor_id', 'unknown-actor')
        session_id = body.get('session_id', 'unknown-session')
        event_data = body.get('event', {})

        # Simple response for testing
        response = {
            "status": "success",
            "message": "Lambda Response Streaming is working",
            "actor_id": actor_id,
            "session_id": session_id,
            "event_received": event_data.get("promptStart", {}).get("promptName", "unknown"),
            "note": "Full Nova Sonic S2S streaming requires workshop SDK"
        }

        logger.info(f"Response: {json.dumps(response, default=str)[:200]}")

        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps(response)
        }

    except Exception as e:
        logger.error(f"Error: {str(e)}", exc_info=True)
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps({
                "status": "error",
                "message": str(e)
            })
        }
