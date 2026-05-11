"""
Lambda handler for WebSocket API with Nova Sonic S2S integration.
"""
import json
import os
import logging
import asyncio
import boto3
from datetime import datetime, timedelta
from typing import Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Environment variables
AGENTCORE_RUNTIME_ARN = os.environ.get('AGENTCORE_RUNTIME_ARN')
STORIES_BUCKET_NAME = os.environ.get('STORIES_BUCKET_NAME')
CONNECTIONS_TABLE_NAME = os.environ.get('CONNECTIONS_TABLE_NAME')
AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')

# DynamoDB client
dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)
connections_table = dynamodb.Table(CONNECTIONS_TABLE_NAME)

# API Gateway Management API client (initialized per connection)
apigw_management_client = None


def get_apigw_client(domain_name: str, stage: str):
    """Get API Gateway Management API client for sending messages."""
    global apigw_management_client
    if not apigw_management_client:
        apigw_management_client = boto3.client(
            'apigatewaymanagementapi',
            endpoint_url=f"https://{domain_name}/{stage}",
            region_name=AWS_REGION
        )
    return apigw_management_client


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for WebSocket events.

    Routes:
    - $connect: Initialize connection, extract actor_id from Cognito
    - $disconnect: Cleanup connection
    - $default: Handle audio streaming and messages
    """
    logger.info(f"Event: {json.dumps(event)}")

    route_key = event.get('requestContext', {}).get('routeKey')
    connection_id = event.get('requestContext', {}).get('connectionId')

    try:
        if route_key == '$connect':
            return handle_connect(event, context)
        elif route_key == '$disconnect':
            return handle_disconnect(event, context)
        elif route_key == '$default':
            return handle_default(event, context)
        else:
            logger.warning(f"Unknown route: {route_key}")
            return {'statusCode': 400, 'body': 'Unknown route'}

    except Exception as e:
        logger.error(f"Handler error: {str(e)}", exc_info=True)
        return {'statusCode': 500, 'body': f'Internal error: {str(e)}'}


def handle_connect(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handle WebSocket $connect event.

    Extract actor_id from Cognito authorizer and save connection to DynamoDB.
    """
    connection_id = event['requestContext']['connectionId']

    # Extract actor_id from Cognito authorizer context
    authorizer = event.get('requestContext', {}).get('authorizer', {})
    actor_id = authorizer.get('principalId') or authorizer.get('sub')

    if not actor_id:
        logger.error("No actor_id in Cognito authorizer context")
        return {'statusCode': 401, 'body': 'Unauthorized'}

    logger.info(f"Connection: {connection_id}, actor_id: {actor_id}")

    # Save connection to DynamoDB
    connections_table.put_item(
        Item={
            'connection_id': connection_id,
            'actor_id': actor_id,
            'ttl': int((datetime.now() + timedelta(hours=2)).timestamp())
        }
    )

    return {'statusCode': 200, 'body': 'Connected'}


def handle_disconnect(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handle WebSocket $disconnect event.

    Cleanup connection from DynamoDB.
    """
    connection_id = event['requestContext']['connectionId']

    logger.info(f"Disconnect: {connection_id}")

    # Delete connection from DynamoDB
    connections_table.delete_item(Key={'connection_id': connection_id})

    return {'statusCode': 200, 'body': 'Disconnected'}


def handle_default(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handle WebSocket $default route (audio streaming and messages).

    Message format:
    {
        "action": "audio" | "start" | "end",
        "data": "base64_audio_chunk",  // for audio action
        "story_title": "The Gift of the Magi"  // optional, for start action
    }
    """
    connection_id = event['requestContext']['connectionId']
    domain_name = event['requestContext']['domainName']
    stage = event['requestContext']['stage']

    # Get connection info from DynamoDB
    response = connections_table.get_item(Key={'connection_id': connection_id})
    if 'Item' not in response:
        logger.error(f"Connection {connection_id} not found in DynamoDB")
        return {'statusCode': 404, 'body': 'Connection not found'}

    actor_id = response['Item']['actor_id']

    # Parse message body
    body = json.loads(event.get('body', '{}'))
    action = body.get('action')

    logger.info(f"Action: {action}, connection: {connection_id}, actor: {actor_id}")

    if action == 'audio':
        # TODO: Stream audio to Nova Sonic
        # This requires asyncio integration or Lambda streaming response
        logger.info("Audio streaming not yet implemented")
        return {'statusCode': 200, 'body': 'Audio received'}

    elif action == 'start':
        # TODO: Initialize Nova Sonic session with story context
        story_title = body.get('story_title')
        logger.info(f"Starting session for story: {story_title}")
        return {'statusCode': 200, 'body': 'Session started'}

    elif action == 'end':
        # TODO: Cleanup Nova Sonic session
        logger.info("Ending session")
        return {'statusCode': 200, 'body': 'Session ended'}

    else:
        logger.warning(f"Unknown action: {action}")
        return {'statusCode': 400, 'body': 'Unknown action'}


# TODO: Implement async handlers for Nova Sonic streaming
# This requires Lambda streaming response or Step Functions integration
