# Stack 02 - AgentCore Runtime + Memory

Bedrock AgentCore Runtime with persistent Memory for personalized English learning. Deploys serverless agent compute, 2 memory strategies (LearningProgress + StudentPreferences), and automatic Knowledge Base integration. Includes Strands-based agent code with teaching pedagogy system prompt.

![AWS CDK](https://img.shields.io/badge/AWS%20CDK-2.253.1-orange) ![Python](https://img.shields.io/badge/Python-3.11-blue) ![AgentCore](https://img.shields.io/badge/Amazon%20Bedrock-AgentCore-green) ![Strands](https://img.shields.io/badge/Strands-Agent-purple)

---

## Architecture

![Architecture](./imgs/architecture.png)

## What This Stack Does

Deploys a complete AgentCore infrastructure with persistent memory and agent runtime:

- **AgentCore Memory** with 2 strategies (semantic + user preference)
- **AgentCore Runtime** with Strands-based agent code
- **Automatic KB integration** reads KB ID from SSM (Stack 01)
- **IAM roles** with Memory, KB, and Bedrock permissions
- **DynamoDB table** for WebSocket session tracking
- **System prompt** with English teacher pedagogy
- **SSM parameters** for cross-stack communication

Perfect for building a personalized conversational AI tutor that remembers student progress across sessions.

---

## Results

| Metric | Value |
|--------|-------|
| **Memory Strategies** | 2 (LearningProgress + StudentPreferences) |
| **Runtime Type** | Serverless (AgentCore) |
| **Deployment Time** | ~3 minutes |
| **Memory Expiry** | 3 days |
| **Agent Model** | Claude Sonnet 4 (us.anthropic.claude-sonnet-4-20250514-v1:0) |
| **Session Timeout** | 15 minutes idle / 8 hours max |
| **Cost** | <$5/month (runtime + memory) |

**Memory Capabilities:**
```
LearningProgress (semantic):
→ Stories completed with timestamps
→ Vocabulary learned per story
→ Grammar/pronunciation corrections
→ Skill improvements over time

StudentPreferences (user preference):
→ Student's name
→ Learning goals (TOEFL, Cambridge, conversation)
→ English level (beginner, intermediate, advanced)
→ Favorite story genres
```

---

## Quick Start

### Prerequisites

- AWS account with Bedrock AgentCore access
- **Stack 01 (Knowledge Base) deployed first**
- AWS CDK CLI: `npm install -g aws-cdk`
- Python 3.11+
- AWS credentials configured

### Deploy

```bash
# 1. Verify Stack 01 is deployed
aws ssm get-parameter --name /practice-speaking-v2/knowledge-base/kb-id

# 2. Navigate to stack directory
cd 02-agentcore-stack

# 3. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Deploy stack
cdk deploy --require-approval never

# 6. Get outputs
# Output: PracticeSpeaking-AgentCore-dev.MemoryId = abc123
# Output: PracticeSpeaking-AgentCore-dev.AgentRuntimeArn = arn:aws:...
```

### Post-Deployment: Get Memory Strategy IDs

Memory strategies are created automatically during deployment, but their IDs are only available after creation. Retrieve them and redeploy to configure the agent:

```bash
# Get Memory ID from SSM
MEMORY_ID=$(aws ssm get-parameter \
  --name /practice-speaking-v2/agentcore/memory-id \
  --query 'Parameter.Value' \
  --output text)

# List memory records to discover strategy IDs
aws bedrock-agentcore list-memory-records \
  --memory-id $MEMORY_ID \
  --namespace "/strategies/" \
  --region us-east-1
```

Strategy IDs will appear in the namespace paths (format: `LearningProgress-Af6i7o6Ytb`, `StudentPreferences-u6l3jk4mFs`).

**Redeploy with Strategy IDs:**

```bash
# Set environment variables with your actual strategy IDs
export FACTS_STRATEGY_ID="LearningProgress-Af6i7o6Ytb"  # Replace with yours
export PREFERENCES_STRATEGY_ID="StudentPreferences-u6l3jk4mFs"  # Replace with yours
export KB_ID="30EAQWDTTE"  # From SSM: /practice-speaking-v2/knowledge-base/kb-id
export MODEL_ID="us.anthropic.claude-sonnet-4-20250514-v1:0"

# Redeploy to update Runtime environment variables
cdk deploy
```

This ensures the agent can retrieve and store memories correctly.

### Test the Agent

Use the provided test scripts in the parent directory:

```bash
# Test basic invocation (single message)
python ../test_agent_streaming.py

# Test multi-turn conversation with corrections
python ../test_agent_memory.py

# Test returning user memory (run after first test + 2-minute wait)
python ../test_returning_user_now.py
```

**Expected behavior:**
- ✅ Agent responds as friendly English teacher
- ✅ Gives pronunciation corrections one at a time
- ✅ Provides 5-star rating at session end
- ✅ Remembers student name (Maria)
- ✅ **Memory persists after ~2 minutes** (indexing delay)

**Verify memory records:**
```bash
MEMORY_ID=$(aws ssm get-parameter \
  --name /practice-speaking-v2/agentcore/memory-id \
  --query 'Parameter.Value' \
  --output text)

# Check LearningProgress memories
aws bedrock-agentcore list-memory-records \
  --memory-id $MEMORY_ID \
  --namespace "/strategies/LearningProgress-XXXXX/actors/test-user-maria-001/" \
  --region us-east-1

# Check StudentPreferences memories
aws bedrock-agentcore list-memory-records \
  --memory-id $MEMORY_ID \
  --namespace "/strategies/StudentPreferences-XXXXX/actors/test-user-maria-001/" \
  --region us-east-1
```

**Check CloudWatch Logs:**
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/PracticeSpeakingAgent-XXXXX-DEFAULT \
  --since 10m \
  --format short \
  --region us-east-1
```

---

## Files

| File/Directory | Purpose |
|----------------|---------|
| `app.py` | CDK entry point, creates AgentCore stack |
| `requirements.txt` | Python dependencies (aws-cdk-lib==2.253.1) |
| `README.md` | This file |
| `../stacks/agentcore_stack.py` | Stack definition (wires constructs) |
| `../agentcore/agentcore_memory.py` | Memory construct with 2 strategies |
| `../agentcore/agentcore_role.py` | IAM role with Memory, KB, Bedrock permissions |
| `../agentcore/agentcore_deployment.py` | Runtime construct with code packaging |
| `../agentcore/agent_code/practice_speaking_agent.py` | Strands agent with system prompt |
| `../agentcore/agent_code/search_knowledge_base.py` | KB retrieval tool |
| `../agentcore/scripts/create_deployment_package.sh` | Build script for agent code |
| `../databases/databases.py` | DynamoDB sessions table construct |

---

## How It Works

### Deployment Flow

The stack automatically executes these steps on `cdk deploy`:

1. **Read KB ID from SSM** (exported by Stack 01)
   - Parameter: `/practice-speaking-v2/knowledge-base/kb-id`
   - Fails fast if Stack 01 not deployed
2. **Create DynamoDB Sessions Table**
   - Partition key: `connection_id` (WebSocket connection tracking)
   - TTL enabled for automatic cleanup
3. **Create AgentCore Memory**
   - Memory execution role (for Bedrock model invocation)
   - 2 strategies: `LearningProgress` (semantic) + `StudentPreferences` (user preference)
   - 3-day event expiry
   - Export Memory ID to SSM: `/practice-speaking-v2/agentcore/memory-id`
4. **Create IAM Role for Runtime**
   - CloudWatch Logs write access
   - Memory read/write access (using Memory ARN)
   - Knowledge Base retrieve access (using KB ARN from SSM)
   - Bedrock model invocation (Claude Sonnet 4)
5. **Build Agent Code Package**
   - Run `create_deployment_package.sh` to bundle:
     - `practice_speaking_agent.py` (Strands agent + system prompt)
     - `search_knowledge_base.py` (KB retrieval tool)
     - Dependencies: `bedrock-agentcore==1.9.0`, `strands-agents`
   - Upload to S3 as CDK asset
6. **Create AgentCore Runtime**
   - Entry point: `practice_speaking_agent.py`
   - Runtime: Python 3.11
   - Network: Public
   - Lifecycle: 15 min idle timeout, 8 hour max lifetime
   - Environment variables: Memory ID, KB ID, strategy IDs (placeholders)
   - Export Runtime ARN to SSM: `/practice-speaking-v2/agentcore/runtime-arn`

### Memory Strategies Explained

**LearningProgress (Semantic Memory):**
- **Purpose**: Track what the student has learned over time
- **Stores**:
  - Stories completed with timestamps ("Finished 'The Gift of the Magi' on 2025-01-15")
  - Vocabulary learned per story ("New words: generous, sacrifice, ironic")
  - Grammar corrections given ("Corrected 'persons' → 'people' 3 times")
  - Pronunciation improvements ("TH sounds improved from 60% to 85% accuracy")
  - Practice session ratings (1-5 stars)
- **Retrieved by**: Semantic similarity to current conversation
- **Example**: Student asks "What have I learned?" → Agent retrieves all completed lessons

**StudentPreferences (User Preference Memory):**
- **Purpose**: Remember who the student is and how they like to learn
- **Stores**:
  - Student's name ("My name is Maria")
  - Learning goals ("Preparing for TOEFL exam")
  - English level ("Intermediate, B2 level")
  - Favorite story genres ("Loves mystery and adventure stories")
  - Conversation style preferences ("Prefers slower speech with more examples")
- **Retrieved by**: Actor ID (persists across all sessions)
- **Example**: Student returns after 1 week → Agent says "Welcome back, Maria!"

### Agent System Prompt Philosophy

The agent is a **kind, encouraging American English teacher** with these core principles:

**Teaching Approach:**
- One correction at a time (grammar OR pronunciation, never both)
- Encourage first, correct second ("Good thought! Just a small note...")
- Specific feedback with phonetic examples
- Student retries after corrections
- No retelling (student already knows the story)

**Memory Integration:**
- Use student's name consistently
- Reference progress from previous sessions
- Show continuity ("Last week 'th' sounds were hard, now much better!")
- Suggest next lesson based on history

**5-Star Rating System (at session end):**
- 1: Difficult to understand
- 2: Understandable but many errors
- 3: Mostly clear but needs practice
- 4: Very good with a few mistakes
- 5: Fluent and natural

**Session Flow:**
1. Greet student warmly (check memory for returning students)
2. Read story together, sentence by sentence
3. Discuss story with open-ended questions
4. Practice speaking skills (pronunciation, grammar, fluency)
5. End with rating (1-5 stars) and save progress to memory

---

## Architecture

### Stack Resources

```
┌─────────────────────────────────────────────────────────────┐
│               02-agentcore-stack (CDK)                      │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐         ┌────────────────────────┐       │
│  │  DynamoDB    │         │  AgentCore Memory      │       │
│  │  Sessions    │         │  • LearningProgress    │       │
│  │  Table       │         │  • StudentPreferences  │       │
│  └──────────────┘         └────────────────────────┘       │
│                                     │                        │
│                                     │                        │
│  ┌──────────────┐                  ▼                        │
│  │  IAM Role    │         ┌────────────────────────┐       │
│  │  • Memory    │────────▶│  AgentCore Runtime     │       │
│  │  • KB        │         │  • Strands Agent       │       │
│  │  • Bedrock   │         │  • System Prompt       │       │
│  └──────────────┘         │  • KB Tool             │       │
│                            └────────────────────────┘       │
│                                     │                        │
│                                     ▼                        │
│                            ┌────────────────────────┐       │
│                            │  Knowledge Base        │       │
│                            │  (from Stack 01)       │       │
│                            │  via SSM: kb-id        │       │
│                            └────────────────────────┐       │
│                                                              │
│  SSM Parameters:                                            │
│  • /practice-speaking-v2/agentcore/memory-id               │
│  • /practice-speaking-v2/agentcore/runtime-arn             │
│  • /practice-speaking-v2/knowledge-base/kb-id (read-only) │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Cross-Stack Dependencies

Stack 02 reads from Stack 01 via SSM Parameter Store:

```
Stack 01 (Knowledge Base)
│
├─ Creates: /practice-speaking-v2/knowledge-base/kb-id
│
▼
Stack 02 (AgentCore) - Reads KB ID at CDK synth time
│
├─ Uses KB ID in: IAM role permissions, Runtime environment
└─ Creates: /practice-speaking-v2/agentcore/memory-id
           /practice-speaking-v2/agentcore/runtime-arn
```

---

## References

- [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [AgentCore Memory](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore-memory.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [Strands Agents](https://github.com/Strands-AI/strands?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [Claude Sonnet 4](https://docs.aws.amazon.com/bedrock/latest/userguide/model-parameters-anthropic-claude.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [AWS CDK Python](https://docs.aws.amazon.com/cdk/v2/guide/work-with-cdk-python.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)

---

## Troubleshooting

| Symptom | Cause | Resolution |
|---------|-------|------------|
| **Agent returns 500 error** | Missing CloudWatch Logs permissions or wrong log group pattern | Verify IAM policy uses `/aws/bedrock-agentcore/*` (hyphen, not slash). Check logs are being created. |
| **AccessDeniedException: inference-profile** | IAM missing inference profile permissions | Add `arn:aws:bedrock:*:{account}:inference-profile/*` to IAM policy |
| **AccessDeniedException: multi-region models** | IAM restricted to specific region | Use wildcard region: `arn:aws:bedrock:*::foundation-model/anthropic.claude-*` |
| **Agent doesn't remember returning users** | Memory indexing takes ~2 minutes | Wait 2 minutes after first session before testing memory retrieval |
| **Retrieved 0 memories from namespace** | Strategy IDs not set or incorrect | Export `FACTS_STRATEGY_ID` and `PREFERENCES_STRATEGY_ID` env vars, then redeploy |
| **strands-agents module not found in package** | Deployment package missing ARM64 build | Rebuild with `uv pip install --python-platform aarch64-manylinux2014` |
| `Could not read KB ID from SSM` during `cdk synth` | Stack 01 not deployed yet | Deploy Knowledge Base stack first: `cd 01-kb-stack && cdk deploy` |
| Memory not persisting across sessions | `actor_id` not passed or differs between sessions | Verify same `actor_id` (e.g., Cognito sub) used across sessions |
| Knowledge Base search returns no results | KB ID mismatch or IAM permissions | Verify KB ID in SSM matches deployed KB. Check IAM has `bedrock:Retrieve` permission |
| Agent code changes not reflected | Package not rebuilt | Rebuild: `cd ../agentcore/scripts && bash create_deployment_package.sh ../agent_code`, then `cdk deploy` |
| Runtime times out on invocation | Network connectivity or timeout settings | Check CloudWatch Logs. Verify PUBLIC mode. Default: 15 min idle / 8 hour max |

---

## FAQ

### How do I update the system prompt?

Edit `../agentcore/agent_code/practice_speaking_agent.py` and modify the `SYSTEM_PROMPT` variable. Then:

```bash
cd ../agentcore/scripts
bash create_deployment_package.sh ../agent_code
cd ../../02-agentcore-stack
cdk deploy
```

### How do I add more tools to the agent?

Create a new tool file in `../agentcore/agent_code/`:

```python
# my_new_tool.py
from strands import tool

@tool
def my_new_tool(param: str) -> str:
    """Tool description."""
    return "result"
```

Import and add to agent in `practice_speaking_agent.py`:

```python
from my_new_tool import my_new_tool

_agent = Agent(
    model=BedrockModel(model_id=MODEL_ID),
    system_prompt=SYSTEM_PROMPT,
    tools=[search_knowledge_base, my_new_tool],  # Add here
    session_manager=session_manager,
)
```

Rebuild and redeploy as described above.

### How do I invoke the agent from my application?

Use the Bedrock AgentCore Runtime API:

```python
import boto3

bedrock = boto3.client('bedrock-agent-runtime', region_name='us-east-1')

runtime_arn = 'arn:aws:bedrock:...'  # Get from SSM

response = bedrock.invoke_agent_core_runtime(
    agentRuntimeArn=runtime_arn,
    runtimeSessionId='unique-session-id',
    actorId='cognito-sub-12345',  # User identifier from Cognito
    inputText='Hello, I want to practice English',
)

# Stream response
for event in response['completion']:
    if 'chunk' in event:
        print(event['chunk']['bytes'].decode('utf-8'))
```

### How do I reset memory for a specific user?

```bash
MEMORY_ID=$(aws ssm get-parameter --name /practice-speaking-v2/agentcore/memory-id --query 'Parameter.Value' --output text)
ACTOR_ID="cognito-sub-12345"

# List memory records
aws bedrock-agent-runtime list-memory-records \
  --memory-id $MEMORY_ID \
  --actor-id $ACTOR_ID \
  --region us-east-1

# Delete specific record
aws bedrock-agent-runtime delete-memory-record \
  --memory-id $MEMORY_ID \
  --memory-record-id <RECORD_ID> \
  --region us-east-1
```

### What happens if I destroy the stack?

All resources are configured with `RemovalPolicy.DESTROY`:
- AgentCore Runtime deleted
- AgentCore Memory deleted (all user data lost)
- DynamoDB table deleted
- IAM roles deleted
- SSM parameters deleted

The stack cleans up completely with `cdk destroy`.

**Note**: Memory data is NOT backed up. If you want to preserve user progress, export memory records before destroying:

```bash
aws bedrock-agent-runtime list-memory-records --memory-id $MEMORY_ID > backup.json
```

### Can I use a different model instead of Claude Sonnet 4?

Yes, edit `../agentcore/agentcore_deployment.py` and change the `MODEL_ID` environment variable:

```python
env_vars = {
    "MODEL_ID": "us.anthropic.claude-haiku-4-20250514-v1:0",  # Haiku for lower cost
    # or
    "MODEL_ID": "us.anthropic.claude-opus-4-20250514-v1:0",  # Opus for highest quality
}
```

Then redeploy. Update IAM role permissions in `../agentcore/agentcore_role.py` if using non-Anthropic models.

---

## Contributing

Contributions are welcome! See [CONTRIBUTING](../../CONTRIBUTING.md) for more information.

---

## Security

If you discover a potential security issue in this project, notify AWS/Amazon Security via the [vulnerability reporting page](http://aws.amazon.com/security/vulnerability-reporting/). Please do **not** create a public GitHub issue.

---

## License

This library is licensed under the MIT-0 License. See the [LICENSE](../../LICENSE) file for details.
