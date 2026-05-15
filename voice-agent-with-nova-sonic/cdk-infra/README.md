# Practice Speaking CDK Infrastructure

AWS CDK infrastructure for English conversation practice with Amazon Nova Sonic, AgentCore Runtime, and Knowledge Base.

## Architecture

![AWS architecture diagram showing three independent stacks: Stack 01 Knowledge Base with S3 and Bedrock KB, Stack 02 AgentCore Memory, Stack 03 Nova Sonic App with Cognito API Gateway Lambda AgentCore Runtime Nova Sonic AppSync and DynamoDB with color-coded data flows](../images/architecture.gif)

---

## Components

| Stack | Description | Services |
|-------|-------------|----------|
| [01-kb-stack/](./01-kb-stack/) | Knowledge Base with S3 for story catalog | ![Bedrock](https://img.shields.io/badge/Amazon-Bedrock-01A88D) ![S3](https://img.shields.io/badge/Amazon-S3-3F8624) |
| [02-agentcore-stack/](./02-agentcore-stack/) | AgentCore Memory (persistent student progress) | ![Bedrock](https://img.shields.io/badge/Amazon-Bedrock-01A88D) |
| [03-serverless-nova-sonic-app/](./03-serverless-nova-sonic-app/) | Complete serverless voice app | ![Lambda](https://img.shields.io/badge/AWS-Lambda-ED7100) ![Cognito](https://img.shields.io/badge/Amazon-Cognito-C7131F) ![AppSync](https://img.shields.io/badge/AWS-AppSync-E7157B) |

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
- ✅ **Knowledge Base** (Stack 01) - Story recommendations with S3 backend
- ✅ **AgentCore Memory** (Stack 02) - Persistent student progress tracking
- ✅ **Nova Sonic App** (Stack 03) - Complete serverless voice app with Cognito, Lambda, AgentCore Runtime, AppSync, DynamoDB

**Stack 03 Deployment:**
See [03-serverless-nova-sonic-app/README.md](./03-serverless-nova-sonic-app/README.md) for detailed deployment instructions.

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

### Stack 03: Nova Sonic App

```bash
cd 03-serverless-nova-sonic-app/cdk
npm ci
cdk deploy --require-approval never
```

See [03-serverless-nova-sonic-app/README.md](./03-serverless-nova-sonic-app/README.md) for complete deployment instructions and configuration options.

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

After deployment, Stack 03 automatically discovers the deployed resources from Stack 01 and 02 via SSM Parameter Store. You only need the API Gateway URL from Stack 03 output:

```bash
cd 03-serverless-nova-sonic-app/cdk
cdk deploy
# Output: ServiceApiEndpointC0AA9658 = https://xxxxx.execute-api.us-east-1.amazonaws.com
```

Open that URL in your browser to use the app.

---

## Testing

### Test Knowledge Base

```bash
cd 01-kb-stack
python test_knowledge_base.py
```

### Test Memory Integration

```bash
cd 03-serverless-nova-sonic-app/app
npm install
npx tsx test-memory-integration.ts
```

### Test Complete App

Open the deployed URL from Stack 03 output (`ServiceApiEndpointC0AA9658`) in your browser, sign up, and start a voice chat.

---

## Architecture Details

### Data Flow

1. **User** authenticates via **Amazon Cognito**
2. **Frontend** (Next.js) connects via **API Gateway + Lambda Function URL** (streaming)
3. **Lambda Service Handler** invokes **AgentCore Runtime**
4. **AgentCore Runtime** processes requests using:
   - **Amazon Nova Sonic** - Bidirectional S2S audio streaming
   - **AgentCore Memory** (Stack 02) - Retrieve/store student progress
   - **Bedrock Knowledge Base** (Stack 01) - Search stories via tool
5. **AppSync Events** push real-time updates back to frontend
6. **DynamoDB** stores session message history

### Memory System

The app uses **Bedrock AgentCore Memory** with semantic search to maintain conversation context across sessions.

**Memory Strategies:**

| Strategy | Namespace | Purpose | Storage |
|----------|-----------|---------|---------|
| **SemanticMemoryStrategy** | `/facts/{actorId}/` | Learning progress: stories completed, vocabulary learned, corrections given | Automatically indexed for semantic search |
| **UserPreferenceMemoryStrategy** | `/preferences/{actorId}/` | Student preferences: name, goals, English level, favorite topics | Key-value store |

**Key Features:**
- Each user's memories stored under their Cognito sub (actor ID)
- Semantic search finds most relevant memories based on current context
- ~2 minute indexing delay after first session before memories become searchable

See the main [README.md](../README.md) for detailed memory implementation code examples.

---

## Cost Estimate

**Monthly cost for 100 active users (10 sessions each, 10 min/session):**

| Service | Cost | Pricing Page |
|---------|------|--------------|
| [Nova Sonic](https://aws.amazon.com/bedrock/nova/pricing/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el) | ~$40 | Speech-to-speech streaming |
| [AgentCore Runtime](https://aws.amazon.com/bedrock/agentcore/pricing/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el) | ~$20 | Agent execution |
| [Lambda](https://aws.amazon.com/lambda/pricing/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el) | ~$10 | Response streaming |
| [Bedrock Knowledge Bases](https://aws.amazon.com/bedrock/knowledge-bases/pricing/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el) | ~$8 | Story retrieval |
| [Cognito](https://aws.amazon.com/cognito/pricing/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el) | Free | < 50K MAUs |
| [DynamoDB](https://aws.amazon.com/dynamodb/pricing/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el) | < $1 | Session storage |
| **Total** | **~$80/month** | |

---

## Troubleshooting

### Memory not persisting

**Cause:** Memory takes ~2 minutes to index after creation

**Solution:** Wait 2 minutes after first session, then test again

### Knowledge Base returns no results

**Cause:** Ingestion job still running or KB ID mismatch

**Solution:** Check ingestion status or verify KB ID in SSM matches deployed KB

### Stack 03 deployment fails

**Solution:** See [03-serverless-nova-sonic-app/README.md](./03-serverless-nova-sonic-app/README.md) troubleshooting section

---

## References

- [CDK Python Documentation](https://docs.aws.amazon.com/cdk/v2/guide/work-with-cdk-python.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [Amazon Nova Sonic](https://aws.amazon.com/ai/generative-ai/nova/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agents-tools-runtime.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [Lambda Function URLs](https://docs.aws.amazon.com/lambda/latest/dg/urls-configuration.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [Cognito Identity Pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-identity.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
