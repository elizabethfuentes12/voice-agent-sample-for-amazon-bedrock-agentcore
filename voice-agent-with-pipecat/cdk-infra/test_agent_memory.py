"""
Test AgentCore Memory persistence across multiple turns.
"""
import boto3
import json
import uuid

RUNTIME_ARN = "arn:aws:bedrock-agentcore:us-east-1:222634367169:runtime/PracticeSpeakingAgent-ct53OkB3WA"

client = boto3.client("bedrock-agentcore", region_name="us-east-1")

# Same actor (student), same session
ACTOR_ID = "test-user-maria-001"
SESSION_ID = str(uuid.uuid4())

def invoke_agent(prompt: str):
    """Invoke agent and return response text."""
    payload = {
        "prompt": prompt,
        "actor_id": ACTOR_ID,
    }

    response = client.invoke_agent_runtime(
        agentRuntimeArn=RUNTIME_ARN,
        runtimeSessionId=SESSION_ID,
        contentType="application/json",
        payload=json.dumps(payload),
    )

    body = response['response'].read().decode('utf-8')
    result = json.loads(body)
    return result['result']

# Turn 1: Introduce self
print("=" * 80)
print("TURN 1: Introduce self")
print("=" * 80)
response1 = invoke_agent("Hello! My name is Maria and I want to practice English.")
print(response1)
print()

# Turn 2: Answer question about story preference
print("=" * 80)
print("TURN 2: Choose story topic")
print("=" * 80)
response2 = invoke_agent("I love adventure stories! Can we practice with an adventure story?")
print(response2)
print()

# Turn 3: Practice pronunciation
print("=" * 80)
print("TURN 3: Practice speaking (with error)")
print("=" * 80)
response3 = invoke_agent("The island was very danger-oss.")
print(response3)
print()

# Turn 4: Retry after correction
print("=" * 80)
print("TURN 4: Retry pronunciation")
print("=" * 80)
response4 = invoke_agent("The island was very dangerous.")
print(response4)
print()

# Turn 5: End session
print("=" * 80)
print("TURN 5: End session")
print("=" * 80)
response5 = invoke_agent("I'm done for today, thank you!")
print(response5)
print()

print("=" * 80)
print(f"Session complete: {SESSION_ID}")
print(f"Actor: {ACTOR_ID}")
print("=" * 80)
