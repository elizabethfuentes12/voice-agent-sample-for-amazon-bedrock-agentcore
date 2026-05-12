# Practice Speaking CDK Infrastructure

AWS CDK infrastructure for English conversation practice with Amazon Nova Sonic, AgentCore Runtime, and Knowledge Base.

## Architecture

![Architecture](../docs/imgs/architecture.png)

---

## Components

| Stack | Description | Services |
|-------|-------------|----------|
| [01-kb-stack/](./01-kb-stack/) | Knowledge Base with S3 for story catalog | ![Bedrock](https://img.shields.io/badge/Amazon-Bedrock-01A88D) ![S3](https://img.shields.io/badge/Amazon-S3-3F8624) |
| [02-agentcore-stack/](./02-agentcore-stack/) | AgentCore Runtime + Memory | ![Bedrock](https://img.shields.io/badge/Amazon-Bedrock-01A88D) ![IAM](https://img.shields.io/badge/AWS-IAM-DD344C) |
| [03-lambda-websocket-stack/](./03-lambda-websocket-stack/) | Lambda + Cognito for secure streaming | ![Lambda](https://img.shields.io/badge/AWS-Lambda-ED7100) ![Cognito](https://img.shields.io/badge/Amazon-Cognito-C7131F) |

---

## Prerequisites

1. **AWS CLI configured**:
   ```bash
   aws configure
   ```

2. **Node.js** (for CDK CLI):
   ```bash
   npm install -g aws-cdk
   ```

3. **Python 3.12+**:
   ```bash
   python3 --version
   ```

4. **Bootstrap CDK** (one-time per region):
   ```bash
   cdk bootstrap aws://ACCOUNT_ID/us-east-1
   ```

---

## Deployment

### Deploy All Stacks

```bash
# 1. Create virtual environment
cd cdk-infra
python3 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set configuration (optional - has defaults)
export STAGE=dev                    # Default: dev
export AWS_REGION=us-east-1         # Default: us-east-1
export ALLOWED_ORIGINS="http://localhost:3000"  # Required for Stack 03

# 4. Deploy everything
cdk deploy --all --require-approval never
```

**Duration**: ~10-15 minutes

**What gets deployed:**
- ✅ **DynamoDB** - WebSocket connection tracking (temporary)
- ✅ **Knowledge Base** - Story recommendations with S3 backend
- ✅ **AgentCore Memory** - Student progress tracking (persistent)
- ✅ **AgentCore Runtime** - English tutor agent with Strands
- ✅ **Cognito** - User authentication (Stack 03)
- ✅ **Lambda** - Nova Sonic streaming handler with IAM auth (Stack 03)

**Configuration is automatic:**
- Memory Strategy IDs fetched via Custom Resource
- KB ID passed via SSM parameters
- IAM permissions configured automatically
- No manual post-deployment steps required

---

## Individual Stack Deployment

Deploy stacks independently if needed:

### Stack 01: Knowledge Base

```bash
cd 01-kb-stack
source .venv/bin/activate
pip install -r requirements.txt
cdk deploy
```

### Stack 02: AgentCore

```bash
cd 02-agentcore-stack
source .venv/bin/activate
pip install -r requirements.txt

# KB_ID is auto-detected from Stack 01 via SSM
cdk deploy
```

### Stack 03: Lambda + Cognito

```bash
cd 03-lambda-websocket-stack
source .venv/bin/activate
pip install -r requirements.txt

# Set allowed origins (REQUIRED)
export ALLOWED_ORIGINS="https://yourdomain.com"
# For local development:
export ALLOWED_ORIGINS="http://localhost:3000"

# Validate security before deploy
../scripts/security-check.sh

cdk deploy
```

---

## Cleanup

Remove all resources:

```bash
cd cdk-infra
source .venv/bin/activate
cdk destroy --all --force
```

**What gets deleted:**
- All Lambda functions
- Cognito User Pool + Identity Pool
- AgentCore Runtime + Memory
- Knowledge Base + S3 bucket (if empty)
- DynamoDB tables
- IAM roles and policies

---

## Stack Outputs

After deployment, retrieve configuration:

```bash
# Lambda Function URL (requires IAM auth)
aws ssm get-parameter \
  --name /practice-speaking/lambda/function-url \
  --query 'Parameter.Value' \
  --output text

# Cognito User Pool ID
aws ssm get-parameter \
  --name /practice-speaking/cognito/user-pool-id \
  --query 'Parameter.Value' \
  --output text

# AgentCore Runtime ARN
aws ssm get-parameter \
  --name /practice-speaking-v2/agentcore/runtime-arn \
  --query 'Parameter.Value' \
  --output text
```

---

## Testing

### Test AgentCore Memory

```bash
cd cdk-infra
python test_agent_memory.py
```

### Test Nova Sonic Locally

```bash
cd test-nova-sonic-local
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python nova_sonic.py --debug
```

### Test Lambda Security

```bash
cd cdk-infra
./scripts/security-check.sh
```

---

## Architecture Details

### Data Flow

1. **User** speaks via browser microphone
2. **Frontend** (React) authenticates with **Cognito** and gets AWS credentials
3. **Frontend** signs request with AWS Signature V4 and calls **Lambda Function URL**
4. **Lambda** streams audio to **Nova Sonic** (bidirectional S2S)
5. **Nova Sonic** generates `textOutput` events with user transcript
6. **Lambda** invokes **AgentCore Runtime** with user message
7. **AgentCore** queries **Memory** (student progress) and **Knowledge Base** (stories)
8. **AgentCore** returns agent response text
9. **Lambda** sends response back to **Nova Sonic** for audio generation
10. **Nova Sonic** streams audio response back to user

### Memory Architecture

- **SemanticMemoryStrategy** (LearningProgress): Stories completed, vocabulary, corrections, ratings
- **UserPreferenceMemoryStrategy** (StudentPreferences): Name, level, goals, preferences
- **Namespace isolation**: Each user's data stored separately by `actor_id`
- **Automatic indexing**: ~2 minute delay after first event creation

### Security

- **Cognito User Pool**: Email + strong password authentication
- **Cognito Identity Pool**: Temporary AWS credentials for frontend
- **Lambda IAM auth**: Requires AWS Signature V4 on all requests
- **CORS**: Restricted to specific domains (no wildcards)
- **Least privilege**: Users can only invoke Lambda, nothing else

---

## Cost Estimate

**Monthly cost for 1,000 users (10 sessions each):**

| Service | Cost |
|---------|------|
| Nova Sonic | ~$40 (10 min sessions) |
| AgentCore | ~$20 |
| Lambda | ~$10 |
| Knowledge Base | ~$8 |
| Cognito | Free (< 50K MAUs) |
| DynamoDB | < $1 |
| **Total** | **~$80/month** |

---

## Troubleshooting

### "ALLOWED_ORIGINS not set"

**Error during Stack 03 deploy**

**Solution:**
```bash
export ALLOWED_ORIGINS="http://localhost:3000"
cdk deploy
```

### "Strategy IDs not found"

**Custom Resource fails to fetch Memory strategies**

**Solution:** Wait 2 minutes after Memory creation, then retry:
```bash
sleep 120
cdk deploy
```

### "Missing Authentication Token"

**Lambda Function URL returns 403**

**Solution:** Frontend must sign requests with AWS Signature V4 (see `03-lambda-websocket-stack/SECURITY.md`)

---

## References

- [CDK Python Documentation](https://docs.aws.amazon.com/cdk/v2/guide/work-with-cdk-python.html)
- [Amazon Nova Sonic](https://aws.amazon.com/ai/generative-ai/nova/)
- [AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agents-tools-runtime.html)
- [Lambda Function URLs](https://docs.aws.amazon.com/lambda/latest/dg/urls-configuration.html)
- [Cognito Identity Pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-identity.html)
