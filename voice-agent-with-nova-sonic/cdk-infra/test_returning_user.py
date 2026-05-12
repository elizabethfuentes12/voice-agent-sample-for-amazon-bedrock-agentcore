"""
Test memory persistence for returning user.
Verify agent remembers:
- Student's name (Maria)
- Previous session happened
- Love for adventure stories
- Pronunciation practice on "dangerous"
"""
import boto3
import json
import uuid

RUNTIME_ARN = "arn:aws:bedrock-agentcore:us-east-1:222634367169:runtime/PracticeSpeakingAgent-ct53OkB3WA"

client = boto3.client("bedrock-agentcore", region_name="us-east-1")

# SAME actor (Maria), NEW session (simulate returning the next day)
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

# Returning user greeting - agent SHOULD remember Maria
print("=" * 80)
print("NEW SESSION - Returning User")
print(f"Actor ID: {ACTOR_ID} (same as previous session)")
print(f"Session ID: {NEW_SESSION_ID} (NEW session)")
print("=" * 80)
print()

response = invoke_agent("Hi! I'm back!")

print(response)
print()
print("=" * 80)
print("EXPECTED: Agent should greet Maria by name and reference previous session")
print("EXPECTED: Agent should remember adventure story preference")
print("EXPECTED: Agent should mention 'dangerous' pronunciation improvement")
print("=" * 80)
