"""
Lambda handler with Response Streaming for Nova Sonic S2S.

Uses Lambda Function URL with InvokeMode.RESPONSE_STREAM for real-time
bidirectional audio streaming with Nova Sonic.

Based on workshop example but adapted for Lambda streaming response.
"""
import json
import os
import logging
import asyncio
import base64
from typing import AsyncIterator
from awslambdaric import LambdaContext
from s2s_session_manager import S2sSessionManager
from agentcore_client import invoke_agentcore
from story_loader import load_story_from_s3

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Environment variables
AGENTCORE_RUNTIME_ARN = os.environ.get('AGENTCORE_RUNTIME_ARN')
STORIES_BUCKET_NAME = os.environ.get('STORIES_BUCKET_NAME')
AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')


def lambda_handler(event: dict, context: LambdaContext) -> dict:
    """
    Lambda handler with response streaming.

    Event format (from Function URL):
    {
        "body": {
            "event": {...},  // Nova Sonic event
            "actor_id": "user-123",
            "session_id": "session-456",
            "story_title": "The Gift of the Magi"  // optional
        }
    }
    """
    try:
        # Parse request body
        body = json.loads(event.get('body', '{}'))
        logger.info(f"Request: {json.dumps(body, default=str)[:200]}")

        # Extract parameters
        actor_id = body.get('actor_id', 'default-actor')
        session_id = body.get('session_id', 'default-session')
        story_title = body.get('story_title')
        nova_event = body.get('event')

        # Initialize response stream
        response_stream = context.response_stream

        # Run async streaming
        asyncio.run(
            handle_streaming(
                response_stream,
                nova_event,
                actor_id,
                session_id,
                story_title
            )
        )

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
            }
        }

    except Exception as e:
        logger.error(f"Handler error: {str(e)}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }


async def handle_streaming(
    response_stream,
    nova_event: dict,
    actor_id: str,
    session_id: str,
    story_title: str = None
):
    """
    Handle bidirectional streaming with Nova Sonic.

    Flow:
    1. Initialize S2sSessionManager
    2. Load story context if provided
    3. Send event to Nova Sonic
    4. Stream responses back to client
    5. On textOutput, invoke AgentCore
    """
    stream_manager = None

    try:
        # Initialize stream manager
        logger.info(f"Initializing stream for actor={actor_id}, session={session_id}")
        stream_manager = S2sSessionManager(
            model_id='amazon.nova-sonic-v1:0',
            region=AWS_REGION
        )

        await stream_manager.initialize_stream()
        logger.info("Stream initialized")

        # Load story context if provided
        story_context = None
        if story_title:
            logger.info(f"Loading story: {story_title}")
            story_context = load_story_from_s3(
                STORIES_BUCKET_NAME,
                story_title,
                AWS_REGION
            )

        # Send event to Nova Sonic
        if nova_event:
            await stream_manager.send_raw_event({'event': nova_event})

        # Stream responses back to client
        async for output_event in stream_output_events(stream_manager, actor_id, session_id, story_context):
            # Write to response stream
            response_stream.write(json.dumps(output_event).encode('utf-8'))
            response_stream.write(b'\n')  # Newline delimiter

        logger.info("Streaming completed")

    except Exception as e:
        logger.error(f"Streaming error: {str(e)}", exc_info=True)
        error_event = {
            'error': str(e),
            'type': 'error'
        }
        response_stream.write(json.dumps(error_event).encode('utf-8'))

    finally:
        if stream_manager:
            await stream_manager.close()


async def stream_output_events(
    stream_manager: S2sSessionManager,
    actor_id: str,
    session_id: str,
    story_context: dict = None
) -> AsyncIterator[dict]:
    """
    Stream output events from Nova Sonic to client.

    On textOutput events, invoke AgentCore for teaching feedback.
    """
    try:
        while stream_manager.is_active:
            try:
                # Get output from Nova Sonic (non-blocking with timeout)
                output_event = await asyncio.wait_for(
                    stream_manager.output_queue.get(),
                    timeout=0.1
                )

                logger.info(f"Output event: {str(output_event)[:100]}")

                # Check if it's a textOutput event (user finished speaking)
                if 'textOutput' in str(output_event):
                    # Extract user text
                    # TODO: Parse textOutput properly from Nova Sonic event
                    user_text = extract_text_from_event(output_event)

                    if user_text and AGENTCORE_RUNTIME_ARN:
                        logger.info(f"Invoking AgentCore with: {user_text}")

                        # Invoke AgentCore for teaching feedback
                        try:
                            agent_response = invoke_agentcore(
                                AGENTCORE_RUNTIME_ARN,
                                actor_id,
                                session_id,
                                user_text,
                                story_context,
                                AWS_REGION
                            )

                            # Yield agent response as a special event
                            yield {
                                'type': 'agentFeedback',
                                'text': agent_response,
                                'timestamp': asyncio.get_event_loop().time()
                            }

                        except Exception as e:
                            logger.error(f"AgentCore invocation failed: {str(e)}")

                # Yield the original Nova Sonic event
                yield output_event

            except asyncio.TimeoutError:
                # No event available, continue
                await asyncio.sleep(0.01)

            except Exception as e:
                logger.error(f"Event processing error: {str(e)}")
                await asyncio.sleep(0.1)

    except Exception as e:
        logger.error(f"Stream error: {str(e)}", exc_info=True)


def extract_text_from_event(event: dict) -> str:
    """
    Extract text from Nova Sonic textOutput event.

    TODO: Implement proper parsing based on Nova Sonic event structure.
    """
    # Placeholder - need to check actual event structure
    if isinstance(event, dict):
        return event.get('textOutput', {}).get('text', '')
    return ''
