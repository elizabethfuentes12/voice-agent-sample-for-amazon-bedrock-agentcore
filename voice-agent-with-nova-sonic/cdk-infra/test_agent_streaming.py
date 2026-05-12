"""
Test AgentCore Runtime with proper StreamingBody reading.
"""
import boto3
import json
import os

# Get runtime ARN from environment
RUNTIME_ARN = os.environ.get(
    "RUNTIME_ARN",
    "arn:aws:bedrock-agentcore:us-east-1:222634367169:runtime/PracticeSpeakingAgent-ct53OkB3WA"
)

client = boto3.client("bedrock-agentcore", region_name="us-east-1")

# Test payload
payload = {
    "prompt": "Hello! My name is Maria and I want to practice English.",
    "actor_id": "test-user-001",
}

print(f"Invoking runtime: {RUNTIME_ARN}")
print(f"Payload: {json.dumps(payload, indent=2)}")
print("-" * 80)

import uuid

response = client.invoke_agent_runtime(
    agentRuntimeArn=RUNTIME_ARN,
    runtimeSessionId=str(uuid.uuid4()),  # Must be UUID format (min 33 chars)
    contentType="application/json",
    payload=json.dumps(payload),
)

print(f"Status Code: {response['statusCode']}")
print(f"Content Type: {response['contentType']}")
print(f"Session ID: {response['runtimeSessionId']}")
print("-" * 80)

# Read the StreamingBody
if 'response' in response:
    body = response['response'].read()
    body_str = body.decode('utf-8')

    print("Agent Response:")
    print(body_str)
    print("-" * 80)

    # Try to parse as JSON
    try:
        result = json.loads(body_str)
        print("\nParsed Result:")
        print(json.dumps(result, indent=2))
    except json.JSONDecodeError:
        print("\n(Response is not JSON)")
