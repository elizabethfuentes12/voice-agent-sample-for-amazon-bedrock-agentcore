# Testing Notebooks

This directory contains Jupyter notebooks for testing Amazon Bedrock services independently of the full application.

## Notebooks

| Notebook | Description | Services Tested |
|----------|-------------|-----------------|
| [test_kb_and_agentcore.ipynb](./test_kb_and_agentcore.ipynb) | Tests Knowledge Base retrieval and AgentCore Runtime with memory persistence | ![Bedrock](https://img.shields.io/badge/Amazon-Bedrock-01A88D?logo=amazon-aws) ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python) |

---

## Prerequisites

1. **Deploy the CDK stack**:
   ```bash
   cd ../cdk-infra
   source .venv/bin/activate
   cdk deploy
   ```

2. **Upload stories to S3**:
   ```bash
   BUCKET=$(aws cloudformation describe-stacks \
     --stack-name PracticeSpeaking-dev \
     --query 'Stacks[0].Outputs[?OutputKey==`StoriesBucketName`].OutputValue' \
     --output text)
   
   aws s3 cp ../stories/ s3://$BUCKET/ --recursive
   ```

3. **Run Knowledge Base ingestion**:
   ```bash
   KB_ID=$(aws ssm get-parameter \
     --name /practice-speaking/knowledge-base/kb-id \
     --query 'Parameter.Value' \
     --output text)
   
   DATA_SOURCE_ID=$(aws bedrock-agent list-data-sources \
     --knowledge-base-id $KB_ID \
     --query 'dataSourceSummaries[0].dataSourceId' \
     --output text)
   
   aws bedrock-agent start-ingestion-job \
     --knowledge-base-id $KB_ID \
     --data-source-id $DATA_SOURCE_ID
   ```

4. **Install dependencies**:
   ```bash
   uv pip install -r requirements.txt
   ```

5. **Start Jupyter**:
   ```bash
   jupyter notebook
   ```

---

## test_kb_and_agentcore.ipynb

### What It Tests

1. **Knowledge Base Retrieval**
   - Query the KB for stories matching a topic or level
   - Verify vector search returns relevant results
   - Check score thresholds and ranking

2. **AgentCore Runtime Invocation**
   - Invoke the agent with streaming responses
   - Pass `actor_id` and `session_id` correctly
   - Verify agent remembers student name and context

3. **Memory Persistence**
   - Same `actor_id` across multiple sessions retains memory
   - Different `actor_id` values have isolated memory
   - Verify LearningProgress and StudentPreferences strategies

4. **Session Management**
   - Each practice session gets a unique `session_id`
   - Conversation turns within a session use the same `session_id`
   - Memory persists using `actor_id` (not `session_id`)

### Key Concepts

#### actor_id vs session_id

| Concept | Description | Scope | Example |
|---------|-------------|-------|---------|
| **actor_id** | Unique user identifier (Cognito User ID / sub) | User lifetime | `"a1b2c3d4-e5f6-4789-abcd-1234567890ab"` |
| **session_id** | Unique practice session identifier | Single session | `"session-2025-01-15-001"` |

**Memory Strategy Behavior:**

- **LearningProgress** (semantic memory):
  - Saved per `actor_id` (user-specific)
  - Available across all sessions for that user
  - Example: "Maria completed 'The Tortoise and the Hare' on Monday" persists to Tuesday

- **StudentPreferences** (user preference memory):
  - Saved per `actor_id` (user-specific)
  - Available across all sessions for that user
  - Example: "Maria's name is Maria and she prefers fairy tales" persists forever

### Expected Results

After running the notebook:

1. **Knowledge Base**: Returns 3 relevant stories with scores > 0.5
2. **First Message**: Agent asks about learning goals or suggests a story
3. **Second Message**: Agent remembers student's name (Maria)
4. **New Session**: Agent still remembers Maria's name and previous progress
5. **Different Actor**: Agent treats Carlos as a new student (no Maria context)

### Troubleshooting

| Issue | Cause | Fix |
|-------|-------|-----|
| `ParameterNotFound` | Stack not deployed | Run `cdk deploy` |
| `ResourceNotFoundException` (KB) | Ingestion not complete | Wait for ingestion job to finish |
| `ValidationException` (Memory) | Strategy IDs not updated | Update Runtime env vars with real strategy IDs |
| Agent doesn't remember name | `actor_id` changed between calls | Use same `actor_id` for continuity |
| No KB results | Stories not uploaded to S3 | Upload stories and re-run ingestion |

---

## Next Steps

After testing with notebooks:

1. **Implement Lambda S2S Handler** (Phase 3)
2. **Deploy API Gateway WebSocket** (Phase 4)
3. **Build React Frontend** (Phase 5)
4. **Test end-to-end flow** with real audio

---

## Contributing

Contributions are welcome! See [CONTRIBUTING](../CONTRIBUTING.md) for more information.

---

## Security

If you discover a potential security issue in this project, notify AWS/Amazon Security via the [vulnerability reporting page](http://aws.amazon.com/security/vulnerability-reporting/). Please do **not** create a public GitHub issue.

---

## License

This library is licensed under the MIT-0 License. See the [LICENSE](../LICENSE) file for details.
