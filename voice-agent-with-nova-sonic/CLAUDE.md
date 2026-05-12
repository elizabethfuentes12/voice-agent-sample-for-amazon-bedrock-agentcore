# Practice Speaking with Amazon Nova Sonic - Project Instructions

## Project Overview

**English conversation practice tutor** with real-time audio streaming and persistent memory.

**Tech Stack:**
- **Amazon Nova Sonic** - S2S bidirectional audio streaming
- **Lambda Response Streaming** - Real-time audio handling (AWS 2023+ feature)
- **AgentCore Runtime** - Serverless agent with Strands
- **AgentCore Memory** - Persistent learning progress across sessions
- **Bedrock Knowledge Base** - Story-based conversation practice
- **AWS CDK** - Infrastructure as code (Python)

**Use Case**: Personalized English tutor that remembers student name, lesson progress, vocabulary, and skill improvements across sessions.

---

## Current Status (2026-05-11)

### ✅ Deployed

**Stack 01 (Knowledge Base):**
- KB ID: `30EAQWDTTE`
- Stories bucket ready for content upload
- S3 Vectors for economical vector storage

**Stack 02 (AgentCore):**
- Runtime ARN: `arn:aws:bedrock-agentcore:us-east-1:222634367169:runtime/PracticeSpeakingAgent-ct53OkB3WA`
- Memory ID: `PracticeSpeakingMemoryV2-SrViXnAs8i`
- Strategy IDs:
  - Facts: `LearningProgress-Af6i7o6Ytb`
  - Preferences: `StudentPreferences-u6l3jk4mFs`
- Model: `us.anthropic.claude-sonnet-4-20250514-v1:0`

**Testing:**
- ✅ Agent working (returns 200 status)
- ✅ Memory persists after ~2 min indexing delay
- ✅ Agent remembers student name and preferences

### 🚧 Ready to Deploy (PRODUCTION-READY SECURITY)

**Stack 03 (Lambda + Cognito):**
- ✅ Cognito User Pool + Identity Pool for authentication
- ✅ IAM authentication on Lambda Function URL (AWS Signature V4)
- ✅ CORS restricted to specific domains (no wildcards)
- ✅ Strong password policy enforced
- ✅ Lambda Function URL with Response Streaming

**To Deploy:**
```bash
# Run security validation first
cd cdk-infra
./scripts/security-check.sh

# Set allowed origins (REQUIRED)
export ALLOWED_ORIGINS="https://yourdomain.com"
# For local development:
export ALLOWED_ORIGINS="http://localhost:3000"

# Deploy
cd 03-lambda-websocket-stack
source .venv/bin/activate
pip install -r requirements.txt
cdk deploy
```

### 📋 TODO

**Stack 04 (Frontend):**
- React app with audio recording
- Cognito authentication
- WebSocket/HTTP streaming client
- Story selection UI

---

## Architecture Decisions

### Lambda Response Streaming (NEW!)

**Choice**: Lambda Function URL with `InvokeMode.RESPONSE_STREAM`

**Why:**
- ✅ **Serverless real** - Pay-per-use, no "always running"
- ✅ **Modern AWS feature** (2023+) - Designed for cases like Nova Sonic
- ✅ **Up to 200 MB payload** (vs 6 MB normal limit)
- ✅ **15 min timeout** - Sufficient for conversations
- ✅ **asyncio native** - Python async/await works naturally
- ✅ **Simpler than WebSocket API** - No proxy, direct streaming

**Flow:**
```
Frontend → Lambda Function URL (RESPONSE_STREAM)
            ↓ asyncio event loop
          Nova Sonic Bidirectional Stream
            ↓ textOutput events
          AgentCore Runtime
            ↓ Memory retrieval/storage
          AgentCore Memory
```

**Alternatives Considered:**
- ❌ **WebSocket API + Lambda proxy** - More complex, worse DX
- ❌ **ECS Fargate** - Works but costs ~$15-30/month "always running" (can scale to 0 but not default)
- ❌ **App Runner** - Good but Lambda streaming is simpler

### No Cognito in Stack 03

Cognito User Pool will be in **Stack 04 (Frontend)** where it makes more sense:
- Frontend handles login/registration
- Frontend gets JWT token
- Frontend passes `actor_id` (Cognito sub) in Lambda requests

### Memory Strategies

**1. LearningProgress** (SemanticMemoryStrategy):
- Stories completed with timestamps
- Vocabulary learned per story
- Grammar/pronunciation corrections given
- Skill improvements over time
- Practice session ratings (1-5 stars)

**2. StudentPreferences** (UserPreferenceMemoryStrategy):
- Student's name
- Learning goals (TOEFL, Cambridge, conversation)
- English level (beginner, intermediate, advanced)
- Favorite story genres

**Key Discovery**: Memory takes ~2 minutes to index after creation. This is **expected behavior**, not a bug.

### Knowledge Base Strategy

**Purpose**: Story catalog for conversation practice

**Not Used During Practice**: Story content passed by frontend OR loaded by Lambda from S3

**Usage**: Frontend can query KB for story recommendations by level/genre

---

## CDK Project Structure

```
cdk-infra/
├── 01-kb-stack/                    ✅ Deployed (KB with stories)
├── 02-agentcore-stack/             ✅ Deployed (Runtime + Memory)
├── 03-lambda-websocket-stack/      🚧 Ready (Lambda Response Streaming)
├── 04-frontend-stack/              📋 TODO (React + CloudFront)
├── agentcore/
│   ├── agentcore_memory.py         # CfnMemory with 2 strategies
│   ├── agentcore_role.py           # IAM with all permissions
│   ├── agentcore_deployment.py     # CfnRuntime with code
│   └── agent_code/
│       ├── practice_speaking_agent.py  # Strands agent + system prompt
│       └── search_knowledge_base.py    # KB retrieval tool
├── lambdas/
│   └── s2s_handler/
│       ├── index.py                    # Response streaming handler
│       ├── s2s_session_manager.py      # Nova Sonic streaming (from workshop)
│       ├── s2s_events.py               # Event constructors
│       ├── agentcore_client.py         # Invoke AgentCore
│       └── story_loader.py             # Load stories from S3
├── knowledge_bases/                # KB construct
├── databases/                      # DynamoDB table
├── test-nova-sonic-local/          # Local testing with console Python
└── NEXT_STEPS.md                   # Implementation guide
```

---

## System Prompt Philosophy

**Persona**: Kind, encouraging American English teacher

**Teaching Approach:**
- **One correction at a time** - Grammar OR pronunciation (never both)
- **Encourage first, correct second** - Always start with "Good thought!"
- **Specific feedback** - Use phonetic examples ("'th' in 'think' is soft")
- **Student retries** - Ask them to repeat corrected sentence/word
- **No retelling** - Student already knows story, guide conversation

**Memory Integration:**
- **Use student's name** - Ask on first meeting, use consistently
- **Reference progress** - "Last week 'th' sounds were hard, now much better!"
- **Continuity** - "Welcome back, [Name]! Last time you practiced [story]..."
- **Suggest next lesson** - "You finished Story 1 and 2. Ready for Story 3?"

**5-Star Rating System** (at session end):
- 1: Difficult to understand
- 2: Understandable but many errors
- 3: Mostly clear but needs practice
- 4: Very good with few mistakes
- 5: Fluent and natural

**Example Corrections:**
```
Student: "The island was very danger-oss."
Agent: "You're close! The word is 'dangerous'—pronounced 'DAIN-jer-uhs.' Let's say it together."

Student: "There are two persons in the story."
Agent: "Nice sentence! Just a small note—we usually say 'two people,' not 'two persons.' Want to try that again?"
```

---

## Deployment Commands

### Stack 02 (AgentCore) - Already Deployed

```bash
cd cdk-infra/02-agentcore-stack
source .venv/bin/activate

# Set strategy IDs from memory
export FACTS_STRATEGY_ID="LearningProgress-Af6i7o6Ytb"
export PREFERENCES_STRATEGY_ID="StudentPreferences-u6l3jk4mFs"
export KB_ID="30EAQWDTTE"
export MODEL_ID="us.anthropic.claude-sonnet-4-20250514-v1:0"

cdk deploy
```

### Stack 03 (Lambda Streaming) - Ready to Deploy

```bash
cd cdk-infra/03-lambda-websocket-stack
source .venv/bin/activate
cdk deploy
```

**Expected Output:**
- Lambda Function URL with RESPONSE_STREAM mode
- SSM parameter: `/practice-speaking/lambda/function-url`

---

## Testing

### Test AgentCore (Already Working)

```bash
cd cdk-infra
python test_agent_streaming.py          # Single message
python test_agent_memory.py             # Multi-turn conversation
python test_returning_user_now.py       # Memory persistence
```

### Test Nova Sonic Locally (Before Stack 03)

```bash
cd cdk-infra/test-nova-sonic-local
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Set AWS credentials
export AWS_ACCESS_KEY_ID="..."
export AWS_SECRET_ACCESS_KEY="..."
export AWS_DEFAULT_REGION="us-east-1"

# Simple test (no barge-in)
python nova_sonic_simple.py

# Full test (with barge-in)
python nova_sonic.py --debug
```

⚠️ **Use headset** - PyAudio has echo issues with speakers

### Test Lambda Streaming (After Stack 03 Deploy)

```bash
FUNCTION_URL=$(aws ssm get-parameter \
  --name /practice-speaking/lambda/function-url \
  --query 'Parameter.Value' \
  --output text)

curl -X POST $FUNCTION_URL \
  -H "Content-Type: application/json" \
  -d '{
    "actor_id": "test-user-001",
    "session_id": "test-session-001",
    "event": {
      "promptStart": {
        "promptName": "test-prompt"
      }
    }
  }' \
  --no-buffer
```

---

## Cost Breakdown

| Service | Monthly Cost (Estimated) |
|---------|--------------------------|
| **Lambda Response Streaming** | **$5-10** |
| AgentCore Runtime | $20 |
| AgentCore Memory | Included |
| Knowledge Base | $8 |
| S3 | < $1 |
| CloudFront (Stack 04) | $1-5 |
| **Total** | **~$35-45/month** |

**Pay-per-use model** - No "always running" costs

---

## Key Files

### Infrastructure
- `stacks/lambda_websocket_stack.py` - Lambda streaming stack (Stack 03)
- `agentcore/agentcore_deployment.py` - Runtime deployment (Stack 02)
- `agentcore/agentcore_memory.py` - Memory with 2 strategies (Stack 02)
- `agentcore/agentcore_role.py` - IAM permissions (Stack 02)

### Agent Code
- `agentcore/agent_code/practice_speaking_agent.py` - Strands agent + system prompt
- `lambdas/s2s_handler/index.py` - Response streaming handler
- `lambdas/s2s_handler/s2s_session_manager.py` - Nova Sonic streaming (from workshop)

### Documentation
- `cdk-infra/README.md` - Main CDK documentation
- `cdk-infra/02-agentcore-stack/README.md` - AgentCore stack docs
- `cdk-infra/03-lambda-websocket-stack/README.md` - Lambda streaming docs
- `cdk-infra/NEXT_STEPS.md` - Implementation guide

---

## Troubleshooting

### Memory Not Persisting

**Problem**: Agent doesn't remember returning users

**Cause**: Memory takes ~2 minutes to index after creation

**Solution**: Wait 2 minutes after first session, then test again

### Lambda Deployment Fails

**Problem**: `Function already exists in stack`

**Solution**: Delete old stack resources first:
```bash
aws lambda delete-function --function-name PracticeSpeaking-S2sHandler
aws cloudformation delete-stack --stack-name PracticeSpeaking-LambdaWebSocket-dev
```

### AWS Credentials Expired

**Problem**: `ExpiredToken: The security token included in the request is expired`

**Solution**:
```bash
aws sso login
# Or refresh your credentials
```

---

## Session Management

**actor_id**: Unique user identifier (Cognito sub) - persists across ALL sessions

**session_id**: Unique practice session identifier - new for EACH session

**Memory Isolation**: Each user's progress stored separately using `actor_id`

---

## References

- [Lambda Response Streaming](https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html)
- [Amazon Nova Sonic](https://aws.amazon.com/ai/generative-ai/nova/speech/)
- [AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agents-tools-runtime.html)
- [Strands Agents](https://strandsagents.com/)
- [Nova Sonic Workshop](https://github.com/aws-samples/amazon-nova-samples/tree/main/speech-to-speech/workshops)
