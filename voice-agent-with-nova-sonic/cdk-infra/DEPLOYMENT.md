# Practice Speaking - CDK Deployment Guide

This project uses **multiple CDK stacks** that must be deployed in order.
Each stack is independent and communicates via SSM Parameter Store.

## Architecture Overview

```
01-kb-stack         → Creates Knowledge Base, exports KB ID to SSM
                    ↓
02-agentcore-stack  → Reads KB ID from SSM, creates Memory + Runtime
```

## Deployment Order

### Prerequisites

```bash
# Set AWS credentials
export AWS_REGION=us-east-1
export CDK_DEFAULT_REGION=us-east-1
export CDK_DEFAULT_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
export STAGE=dev
```

### Stack 01: Knowledge Base

Creates Bedrock Knowledge Base with S3 Vectors.

```bash
cd 01-kb-stack
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Synth and deploy
cdk synth
cdk deploy
```

**Verify deployment:**
```bash
aws ssm get-parameter --name /practice-speaking/knowledge-base/kb-id
```

**Upload stories:**
```bash
BUCKET=$(aws ssm get-parameter --name /practice-speaking/knowledge-base/stories-bucket --query 'Parameter.Value' --output text)
aws s3 cp stories/ s3://$BUCKET/ --recursive

# Start ingestion
KB_ID=$(aws ssm get-parameter --name /practice-speaking/knowledge-base/kb-id --query 'Parameter.Value' --output text)
DATA_SOURCE_ID=$(aws bedrock-agent list-data-sources --knowledge-base-id $KB_ID --query 'dataSourceSummaries[0].dataSourceId' --output text)
aws bedrock-agent start-ingestion-job --knowledge-base-id $KB_ID --data-source-id $DATA_SOURCE_ID
```

### Stack 02: AgentCore

Creates AgentCore Memory and Runtime (reads KB ID from SSM).

```bash
cd ../02-agentcore-stack
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Synth and deploy
cdk synth
cdk deploy
```

**Verify deployment:**
```bash
aws ssm get-parameter --name /practice-speaking/agentcore/memory-id
aws ssm get-parameter --name /practice-speaking/agentcore/runtime-arn
```

**Get Memory Strategy IDs:**
```bash
MEMORY_ID=$(aws ssm get-parameter --name /practice-speaking/agentcore/memory-id --query 'Parameter.Value' --output text)
aws bedrock-agent-runtime get-agent-memory --memory-id $MEMORY_ID
```

## Cleanup

Destroy stacks in **reverse order**:

```bash
# Stack 02 first
cd 02-agentcore-stack
cdk destroy

# Stack 01 second
cd ../01-kb-stack
cdk destroy
```

## Troubleshooting

### Error: "SSM Parameter not found"

This means you're trying to deploy Stack 02 before Stack 01 is complete.
Deploy Stack 01 first and verify the KB ID is in SSM.

### Knowledge Base Creation Fails

Check CloudWatch Logs for the Custom Resource Lambda:
```bash
aws logs tail /aws/lambda/PracticeSpeaking-KB-dev-KBVectorCreator* --follow
```

### AgentCore Memory in Transitional State

If Memory gets stuck in CREATING state during rollback:
1. Wait 5-10 minutes for the operation to complete
2. Try deleting the stack again
3. If it still fails, manually delete the Memory via Console
