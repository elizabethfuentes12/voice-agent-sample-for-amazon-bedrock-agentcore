# Stack 02 - AgentCore Memory

Bedrock AgentCore Memory with 3 strategies for personalized English learning: SemanticMemoryStrategy for learning progress, UserPreferenceMemoryStrategy for student preferences, and SummaryMemoryStrategy for session summaries. Memory is used by the Nova Sonic app (Stack 03) to maintain conversation context across sessions.

![AWS CDK](https://img.shields.io/badge/AWS%20CDK-2.279.0-orange) ![Python](https://img.shields.io/badge/Python-3.12+-blue) ![AgentCore](https://img.shields.io/badge/Amazon%20Bedrock-AgentCore-green) ![Strands](https://img.shields.io/badge/Strands-Agent-purple)

---

## What This Stack Does

Deploys AgentCore Memory with three strategies for persistent student data:

- **AgentCore Memory** with 3 built-in strategies (semantic + user preference + summary)
- **SemanticMemoryStrategy** - Stores learning progress, stories completed, vocabulary, corrections
- **UserPreferenceMemoryStrategy** - Stores student name, level, goals, preferences
- **SummaryMemoryStrategy** - Summarizes every practice session, including one **full session summary** per session (new in November 2026)
- **No IAM role** - Built-in strategies run on models that AgentCore manages, so the memory needs no execution role
- **Namespace isolation** - Each student's data stored separately by Cognito sub
- **SSM parameter** exported for Stack 03 to consume

Perfect for maintaining conversation context across sessions in voice-based learning applications.

---

## Results

| Metric | Value |
|--------|-------|
| **Memory Strategies** | 3 (LearningProgress + StudentPreferences + SessionSummaries) |
| **Deployment Time** | ~2 minutes |
| **Memory Expiry** | Short-term events: 3 days. Long-term records: never expire |
| **Indexing Delay** | ~2 minutes after first save |
| **Cost** | < $1/month (memory only) |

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

SessionSummaries (summary):
→ Summary chunks of each practice session
→ One full session summary: where the student left off
```

---

## Quick Start

### Prerequisites

- AWS account with Bedrock AgentCore access
- AWS CDK CLI: `npm install -g aws-cdk`
- Python 3.12+
- AWS credentials configured

### Deploy

```bash
cd 02-agentcore-stack
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cdk deploy
```

**Output:** Memory ID saved to SSM Parameter Store (`/practice-speaking-v3/agentcore/memory-id`). The stack outputs are `MemoryId`, `MemoryArn`, `StackRegion` and `SummaryNamespace`.

**Already deployed an earlier version?** Run `cdk deploy` again. CloudFormation adds the summary strategy and removes the execution role without replacing the memory, so existing records stay.

### Test the Memory

Memory is tested automatically by Stack 03 (Nova Sonic App). After deploying Stack 03:

1. Sign up and log in to the app
2. Start a voice chat and introduce yourself (e.g., "My name is Maria")
3. Wait 2 minutes for memory indexing
4. Start a new session
5. Nova should remember your name

Alternatively, test memory integration directly:

```bash
cd ../03-serverless-nova-sonic-app/app
npm install
npx tsx test-memory-integration.ts
```

---

## Files

| File/Directory | Purpose |
|----------------|---------|
| `app.py` | CDK entry point, creates AgentCore stack |
| `requirements.txt` | Python dependencies (aws-cdk-lib==2.279.0) |
| `agentcore_stack.py` | Stack definition and outputs |
| `agentcore_constructs/agentcore_memory.py` | Memory construct with 3 strategies and the SSM parameter |
| `cdk.json` | CDK app configuration |
| `README.md` | This file |

---

## How It Works

### Deployment Flow

The stack automatically executes these steps on `cdk deploy`:

1. **Create AgentCore Memory** (`PracticeSpeakingMemoryV3`)
   - 3 strategies: `LearningProgressV3` (semantic), `StudentPreferencesV3` (user preference), `SessionSummariesV3` (summary)
   - 3-day event expiry for short-term memory
   - No execution role (built-in strategies only)
2. **Export Memory ID to SSM**: `/practice-speaking-v3/agentcore/memory-id`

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

**SessionSummaries (Summary Memory):**
- **Purpose**: Remember where each practice session ended
- **Namespace**: `/summaries/{actorId}/{sessionId}/` (the session ID is required, because summaries are kept per session)
- **Stores**:
  - Summary chunks with the detail of the conversation
  - One **full session summary** record (`memoryRecordType` = `FULL_SESSION`) with the overall picture, updated as new events arrive
- **Retrieved by**: Actor ID + session ID. Filter on the `x-amz-agentcore-memory-recordType` metadata key to get only the full session summary
- **Example** (when the agent reads the summary at session start): Student returns the next day → Agent says "Last time you stopped at paragraph 3 of 'The Gift of the Magi'"

The strategies extract long-term records from the short-term events the app writes with `CreateEvent`. Records written directly with `BatchCreateMemoryRecords` skip the strategies.

### How do I read a full session summary?

```bash
MEMORY_ID=$(aws ssm get-parameter --name /practice-speaking-v3/agentcore/memory-id --query 'Parameter.Value' --output text)
ACTOR_ID="<cognito-sub>"
SESSION_ID="<session-id>"

aws bedrock-agentcore list-memory-records \
  --memory-id $MEMORY_ID \
  --namespace "/summaries/$ACTOR_ID/$SESSION_ID/" \
  --metadata-filters '[{"left":{"metadataKey":"x-amz-agentcore-memory-recordType"},"operator":"EQUALS_TO","right":{"metadataValue":{"stringValue":"FULL_SESSION"}}}]' \
  --region us-east-1
```

To read records you need `bedrock-agentcore:ListMemoryRecords`, `bedrock-agentcore:RetrieveMemoryRecords` or `bedrock-agentcore:GetMemoryRecord` on the memory ARN.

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

---

## Architecture

### Stack Resources

```
02-agentcore-stack (CDK)
├─ AgentCore Memory: PracticeSpeakingMemoryV3
│   ├─ LearningProgressV3    (semantic)         /facts/{actorId}/
│   ├─ StudentPreferencesV3  (user preference)  /preferences/{actorId}/
│   └─ SessionSummariesV3    (summary)          /summaries/{actorId}/{sessionId}/
└─ SSM Parameter: /practice-speaking-v3/agentcore/memory-id
```

### Cross-Stack Dependencies

Stack 02 does not read anything from Stack 01. Stack 03 reads the memory ID:

```
Stack 02 (AgentCore Memory)
│
├─ Creates: /practice-speaking-v3/agentcore/memory-id
│
▼
Stack 03 (Nova Sonic App) - MEMORY_ID environment variable
```

---

## References

- [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [AgentCore Memory](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [Built-in memory strategies](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/built-in-strategies.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [Summary strategy and full session summaries](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/summary-strategy.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [What's New: AgentCore Memory full session summaries](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-bedrock-agentcore-memory-full-session-summaries?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [AWS::BedrockAgentCore::Memory (CloudFormation)](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-bedrockagentcore-memory.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [AWS CDK Python](https://docs.aws.amazon.com/cdk/v2/guide/work-with-cdk-python.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)

---

## Troubleshooting

| Symptom | Cause | Resolution |
|---------|-------|------------|
| **Agent doesn't remember returning users** | Memory indexing takes ~2 minutes | Wait 2 minutes after first session before testing memory retrieval |
| Memory not persisting across sessions | `actor_id` not passed or differs between sessions | Verify same `actor_id` (e.g., Cognito sub) used across sessions |
| No session summary records | Events not written with `CreateEvent`, or wrong namespace | Write conversation turns with `CreateEvent` (same actor ID and session ID) and list `/summaries/<actorId>/<sessionId>/` |

---

## FAQ

### How do I reset memory for a specific user?

```bash
MEMORY_ID=$(aws ssm get-parameter --name /practice-speaking-v3/agentcore/memory-id --query 'Parameter.Value' --output text)
ACTOR_ID="<cognito-sub>"

# List memory records
aws bedrock-agentcore list-memory-records \
  --memory-id $MEMORY_ID \
  --namespace "/facts/$ACTOR_ID/" \
  --region us-east-1

# Delete specific record
aws bedrock-agentcore delete-memory-record \
  --memory-id $MEMORY_ID \
  --memory-record-id <RECORD_ID> \
  --region us-east-1
```

Repeat with `/preferences/$ACTOR_ID/` and `/summaries/$ACTOR_ID/<session-id>/`.

### What happens if I destroy the stack?

All resources are configured with `RemovalPolicy.DESTROY`:
- AgentCore Memory deleted (all user data lost)
- SSM parameter deleted

The stack cleans up completely with `cdk destroy`.

**Note**: Memory data is NOT backed up. If you want to preserve user progress, export memory records before destroying:

```bash
aws bedrock-agentcore list-memory-records --memory-id $MEMORY_ID --namespace "/facts/$ACTOR_ID/" > backup.json
```

### Where are the agent, system prompt and tools?

In Stack 03. See [03-serverless-nova-sonic-app](../03-serverless-nova-sonic-app/README.md).

---

## Contributing

Contributions are welcome! See [CONTRIBUTING](../../../CONTRIBUTING.md) for more information.

---

## Security

If you discover a potential security issue in this project, notify AWS/Amazon Security via the [vulnerability reporting page](http://aws.amazon.com/security/vulnerability-reporting/). Please do **not** create a public GitHub issue.

---

## License

This library is licensed under the MIT-0 License. See the [LICENSE](../../../LICENSE) file for details.
