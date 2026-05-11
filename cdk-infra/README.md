# Practice Speaking CDK Infrastructure

This directory contains the AWS CDK infrastructure for the Practice Speaking application using Amazon Nova Sonic, Amazon Bedrock AgentCore Runtime, and Amazon Bedrock Knowledge Base with S3 Vectors.

![Architecture](../docs/architecture.drawio)

**View the diagram**: Open `../docs/architecture.drawio` in [draw.io](https://app.diagrams.net/) or VS Code with the draw.io extension.

---

## Architecture

The infrastructure is organized into modular constructs following AWS CDK best practices:

| Construct | Description | Services |
|-----------|-------------|----------|
| [01-kb-stack/](./01-kb-stack/) | Bedrock Knowledge Base with S3 for story catalog | ![Bedrock](https://img.shields.io/badge/Amazon-Bedrock-01A88D?logo=amazon-aws) ![S3](https://img.shields.io/badge/Amazon-S3-3F8624?logo=amazon-aws) |
| [02-agentcore-stack/](./02-agentcore-stack/) | AgentCore Runtime + Memory for persistent learning | ![Bedrock](https://img.shields.io/badge/Amazon-Bedrock-01A88D?logo=amazon-aws) ![IAM](https://img.shields.io/badge/AWS-IAM-DD344C?logo=amazon-aws) |
| [03-lambda-websocket-stack/](./03-lambda-websocket-stack/) | Lambda S2S Handler + WebSocket API for Nova Sonic | ![Lambda](https://img.shields.io/badge/AWS-Lambda-ED7100?logo=amazon-aws) ![API Gateway](https://img.shields.io/badge/Amazon-API%20Gateway-E7157B?logo=amazon-aws) |
| [04-frontend-stack/](./04-frontend-stack/) (TODO) | React frontend with CloudFront + S3 deployment | ![React](https://img.shields.io/badge/React-18-61DAFB?logo=react) ![CloudFront](https://img.shields.io/badge/Amazon-CloudFront-8C4FFF?logo=amazon-aws) |

---

## Prerequisites

1. **AWS CLI configured** with credentials for your AWS account:
   ```bash
   aws configure
   ```

2. **Node.js** (for AWS CDK CLI):
   ```bash
   # Install CDK CLI globally
   npm install -g aws-cdk
   ```

3. **Python 3.12+** with `uv`:
   ```bash
   # Install uv (if not installed)
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

4. **Bootstrap your AWS account** (one-time per region):
   ```bash
   cdk bootstrap aws://ACCOUNT_ID/us-east-1
   ```

---

## Deployment

### 1. Create Python virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 2. Install dependencies

```bash
uv pip install -r requirements.txt
```

### 3. Synthesize CloudFormation template (optional)

```bash
cdk synth
```

### 4. Deploy the stack

```bash
cdk deploy
```

**Expected duration**: ~5-7 minutes

**What gets deployed:**
- ✅ **DynamoDB Sessions Table** - WebSocket connection tracking
- ✅ **AgentCore Memory** (2 strategies):
  - `LearningProgress` (SemanticMemoryStrategy) - lesson progress, vocabulary, corrections
  - `StudentPreferences` (UserPreferenceMemoryStrategy) - name, goals, favorite genres
- ✅ **Knowledge Base** - Story recommendations with Bedrock Knowledge Base
- ✅ **AgentCore Runtime** - Strands Agent with English teacher persona
- ✅ **IAM Roles** - Permissions for Memory, KB, Bedrock models (all regions), CloudWatch Logs
- ✅ **SSM Parameters** - KB ID, Memory ID, Runtime ARN for runtime access

**Runtime Configuration:**
- Model: `us.anthropic.claude-sonnet-4-20250514-v1:0`
- Architecture: ARM64 (Lambda-compatible)
- Memory: Persistent across sessions (after ~2-minute indexing delay)
- Tools: `search_knowledge_base` (optional, for story recommendations)

---

## Post-Deployment Steps

### 1. Get Memory Strategy IDs

Memory strategies are created automatically during deployment, but their IDs are only available after creation:

```bash
# Get Memory ID from SSM
MEMORY_ID=$(aws ssm get-parameter \
  --name /practice-speaking/agentcore/memory-id \
  --query 'Parameter.Value' \
  --output text \
  --region us-east-1)

# List memory records to find strategy IDs
aws bedrock-agentcore list-memory-records \
  --memory-id $MEMORY_ID \
  --namespace "/strategies/" \
  --region us-east-1
```

Look for strategy IDs in the output (format: `LearningProgress-XXXXX` and `StudentPreferences-XXXXX`).

### 2. Redeploy with Strategy IDs

Set the strategy IDs as environment variables and redeploy:

```bash
export FACTS_STRATEGY_ID="LearningProgress-Af6i7o6Ytb"  # Replace with your actual ID
export PREFERENCES_STRATEGY_ID="StudentPreferences-u6l3jk4mFs"  # Replace with your actual ID
export KB_ID="30EAQWDTTE"  # Replace with your KB ID from SSM
export MODEL_ID="us.anthropic.claude-sonnet-4-20250514-v1:0"

cdk deploy
```

This updates the AgentCore Runtime with the correct strategy IDs for memory persistence.

### 3. Upload Stories to Knowledge Base

```bash
# Get bucket name from CloudFormation outputs
BUCKET=$(aws cloudformation describe-stacks \
  --stack-name PracticeSpeaking-dev \
  --query 'Stacks[0].Outputs[?OutputKey==`StoriesBucketName`].OutputValue' \
  --output text)

# Upload stories (PDFs or text files)
aws s3 cp ../stories/ s3://$BUCKET/ --recursive
```

### 4. Run Knowledge Base Ingestion

```bash
# Get Knowledge Base ID
KB_ID=$(aws ssm get-parameter \
  --name /practice-speaking/knowledge-base/kb-id \
  --query 'Parameter.Value' \
  --output text)

# Get Data Source ID
DATA_SOURCE_ID=$(aws bedrock-agent list-data-sources \
  --knowledge-base-id $KB_ID \
  --query 'dataSourceSummaries[0].dataSourceId' \
  --output text)

# Start ingestion job
JOB_ID=$(aws bedrock-agent start-ingestion-job \
  --knowledge-base-id $KB_ID \
  --data-source-id $DATA_SOURCE_ID \
  --query 'ingestionJob.ingestionJobId' \
  --output text)

# Monitor ingestion status
aws bedrock-agent get-ingestion-job \
  --knowledge-base-id $KB_ID \
  --data-source-id $DATA_SOURCE_ID \
  --ingestion-job-id $JOB_ID
```

**Wait for ingestion to complete** (status: `COMPLETE`) before testing.

---

## Testing

### Test AgentCore Runtime with Python

The repository includes test scripts for verifying agent functionality:

```bash
# Test basic invocation
python test_agent_streaming.py

# Test multi-turn conversation with memory
python test_agent_memory.py

# Test returning user (after 2-minute memory indexing delay)
python test_returning_user_now.py
```

**Expected behavior:**
- ✅ Agent responds as friendly English teacher
- ✅ Remembers student name across conversation
- ✅ Gives pronunciation corrections one at a time
- ✅ Provides 5-star rating at session end
- ✅ **Memory persists after ~2 minutes** (indexing delay)

### Test Knowledge Base via AWS CLI

```bash
KB_ID=$(aws ssm get-parameter \
  --name /practice-speaking/knowledge-base/kb-id \
  --query 'Parameter.Value' \
  --output text)

aws bedrock-agent-runtime retrieve \
  --knowledge-base-id $KB_ID \
  --retrieval-query text="stories about kindness for beginners" \
  --retrieval-configuration '{"vectorSearchConfiguration":{"numberOfResults":3}}' \
  --region us-east-1
```

### Verify Memory Records

```bash
MEMORY_ID=$(aws ssm get-parameter \
  --name /practice-speaking/agentcore/memory-id \
  --query 'Parameter.Value' \
  --output text)

# Check LearningProgress memories (facts)
aws bedrock-agentcore list-memory-records \
  --memory-id $MEMORY_ID \
  --namespace "/strategies/LearningProgress-XXXXX/actors/test-user-001/" \
  --region us-east-1

# Check StudentPreferences memories (preferences)
aws bedrock-agentcore list-memory-records \
  --memory-id $MEMORY_ID \
  --namespace "/strategies/StudentPreferences-XXXXX/actors/test-user-001/" \
  --region us-east-1
```

**Replace `XXXXX`** with your actual strategy IDs.

### Check CloudWatch Logs

```bash
aws logs tail /aws/bedrock-agentcore/runtimes/PracticeSpeakingAgent-XXXXX-DEFAULT \
  --since 10m \
  --format short \
  --region us-east-1
```

Look for:
- `Memory configured: actor=XXX, session=XXX`
- `Retrieved X memories from namespace: /strategies/...`
- `Created event: XXXXX`

---

## Cost Breakdown

| Service | Monthly Cost (Estimated) | Notes |
|---------|--------------------------|-------|
| **S3 Vectors** | **$8/month** | 100K vectors @ 1024 dimensions, 1M queries/month |
| **AgentCore Runtime** | $20/month | Pay-per-invocation (low traffic assumption) |
| **Lambda** | < $1/month | First 1M requests free |
| **DynamoDB** | < $2/month | On-demand, low traffic |
| **S3** | < $1/month | Stories bucket (small files) |
| **API Gateway WebSocket** | $1-5/month | First 1M messages $1 |
| **Total** | **~$32/month** | **vs $720/month with OpenSearch Serverless** |

**Savings**: 95% cheaper than OpenSearch Serverless ($700/month baseline cost).

---

## Cleanup

### Delete the stack

```bash
cdk destroy
```

**Note**: This will delete all resources EXCEPT:
- S3 buckets with objects (must be manually emptied first)
- CloudWatch Logs (retained for 7 days by default)

### Manual cleanup (if needed)

If the stack fails to delete (e.g., Memory resource stuck in transitional state):

1. **Delete Memory manually**:
   ```bash
   MEMORY_ID=$(aws ssm get-parameter \
     --name /practice-speaking/agentcore/memory-id \
     --query 'Parameter.Value' \
     --output text)
   
   aws bedrock-agent-runtime delete-memory --memory-id $MEMORY_ID
   ```

2. **Delete S3 Vector Bucket manually**:
   ```bash
   aws s3vectors delete-index \
     --vector-bucket-name practice-speak-vectors-ACCOUNT_ID \
     --index-name stories-index
   
   aws s3vectors delete-vector-bucket \
     --vector-bucket-name practice-speak-vectors-ACCOUNT_ID
   ```

3. **Delete CloudFormation stack**:
   ```bash
   aws cloudformation delete-stack --stack-name PracticeSpeaking-dev
   ```

---

## Troubleshooting

| Issue | Cause | Fix |
|-------|-------|-----|
| **Agent returns 500 error** | Missing CloudWatch Logs permissions or wrong log group pattern | Verify IAM policy uses `/aws/bedrock-agentcore/*` (hyphen, not slash) |
| **AccessDeniedException for inference-profile** | IAM missing inference profile permissions | Add `arn:aws:bedrock:*:{account}:inference-profile/*` to IAM policy |
| **AccessDeniedException for multi-region models** | IAM restricted to specific region | Use wildcard region: `arn:aws:bedrock:*::foundation-model/*` |
| **Agent doesn't remember returning users** | Memory indexing takes ~2 minutes | Wait 2 minutes after first session, then test again |
| **Retrieved 0 memories from namespace** | Strategy IDs not set or incorrect | Export strategy IDs as env vars and redeploy |
| **strands-agents module not found** | Deployment package missing ARM64 build | Rebuild package with `uv pip install --python-platform aarch64-manylinux2014` |
| `ExpiredToken` during deploy | AWS credentials expired | Run `aws sso login` or refresh credentials |
| `Memory in transitional state` | Memory creation/deletion interrupted | Wait 5 minutes or delete manually via AWS CLI |
| `ParameterNotFound` (SSM) | Stack not fully deployed | Check CloudFormation console for deployment status |

---

## Development Phases

| Phase | Status | Description |
|-------|--------|-------------|
| **Phase 1** | ✅ Complete | Knowledge Base with S3 (Stack 01) |
| **Phase 2** | ✅ Complete | AgentCore Runtime + Memory (Stack 02) |
| **Phase 3a** | 🚧 In Progress | Local Nova Sonic testing (console Python) |
| **Phase 3b** | 🚧 TODO | Lambda S2S Handler (Stack 03) |
| **Phase 3c** | 🚧 TODO | API Gateway WebSocket (Stack 03) |
| **Phase 4** | 🚧 TODO | React Frontend with CloudFront (Stack 04) |

---

## Contributing

Contributions are welcome! See [CONTRIBUTING](../CONTRIBUTING.md) for more information.

---

## Security

If you discover a potential security issue in this project, notify AWS/Amazon Security via the [vulnerability reporting page](http://aws.amazon.com/security/vulnerability-reporting/). Please do **not** create a public GitHub issue.

---

## License

This library is licensed under the MIT-0 License. See the [LICENSE](../LICENSE) file for details.
