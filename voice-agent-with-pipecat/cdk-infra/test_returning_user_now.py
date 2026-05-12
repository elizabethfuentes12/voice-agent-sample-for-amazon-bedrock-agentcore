"""
Test memory persistence AFTER 2-minute indexing delay.
"""
import boto3
import json
import uuid

RUNTIME_ARN = "arn:aws:bedrock-agentcore:us-east-1:222634367169:runtime/PracticeSpeakingAgent-ct53OkB3WA"

client = boto3.client("bedrock-agentcore", region_name="us-east-1")

# SAME actor (Maria), BRAND NEW session
ACTOR_ID = "test-user-maria-001"
NEW_SESSION_ID = str(uuid.uuid4())

def invoke_agent(prompt: str):
    """Invoke agent and return response text."""
    payload = {
        "prompt": prompt,
        "actor_id": ACTOR_ID,
    }

    response = client.invoke_agent_runtime(
        agentRuntimeArn=RUNTIME_ARN,
        runtimeSessionId=NEW_SESSION_ID,
        contentType="application/json",
        payload=json.dumps(payload),
    )

    body = response['response'].read().decode('utf-8')
    result = json.loads(body)
    return result['result']

print("=" * 80)
print("NEW SESSION - Returning User (After Memory Indexing)")
print(f"Actor ID: {ACTOR_ID}")
print(f"Session ID: {NEW_SESSION_ID}")
print("=" * 80)
print()

response = invoke_agent("Hi! I'm back!")

print(response)
print()
print("=" * 80)
print("EXPECTED: Agent should greet MARIA by name")
print("EXPECTED: Agent should mention adventure stories")
print("=" * 80)
