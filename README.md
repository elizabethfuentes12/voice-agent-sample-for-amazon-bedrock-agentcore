# Practice Speaking with Amazon Nova Sonic

An interactive English conversation practice application powered by **Amazon Nova Sonic** (speech-to-speech), **Amazon Bedrock AgentCore Runtime**, and **RAG** (Retrieval-Augmented Generation) with Amazon Bedrock Knowledge Bases.

> **⚠️ Architecture Update:** After testing AWS's official [sample-serverless-nova-sonic-chat](https://github.com/aws-samples/sample-serverless-nova-sonic-chat), we recommend migrating to **AppSync Events** for better scalability and session management. See [Migration to AppSync Events](#migration-to-appsync-events-recommended) below.

## Overview

This application provides a personalized English tutor that remembers your progress across sessions. Practice conversations about stories and lessons with real-time pronunciation feedback, grammar corrections, and progress tracking using Amazon Bedrock AgentCore Memory.

**Key Features:**
- ✅ Real-time bidirectional audio streaming with Amazon Nova Sonic
- ✅ Personalized learning with **AgentCore Memory** (tracks progress, vocabulary, improvements)
- ✅ Story-based practice with **Knowledge Base** integration (upload PDFs)
- ✅ Grammar and pronunciation corrections (one at a time)
- ✅ 5-star rating system with detailed feedback
- ✅ Remembers your name, lessons completed, and skill development
- ✅ AWS CDK infrastructure as code

## Architecture

### Serverless Architecture with AgentCore

```
┌─────────────┐
│ React       │  WebSocket
│ Frontend    │──────────────┐
└─────────────┘              │
                             ▼
                     ┌───────────────┐
                     │ API Gateway   │
                     │ WebSocket API │
                     └───────┬───────┘
                             │
                             ▼
                     ┌───────────────┐
                     │ Lambda        │
                     │ S2S Handler   │◄──── DynamoDB Sessions
                     └───────┬───────┘
                             │
                 ┌───────────┼───────────┐
                 │           │           │
                 ▼           ▼           ▼
         ┌───────────┐ ┌─────────┐ ┌──────────┐
         │ Nova      │ │AgentCore│ │Knowledge │
         │ Sonic S2S │ │ Runtime │ │   Base   │
         └───────────┘ └────┬────┘ └──────────┘
                            │
                       ┌────┴────┐
                       │AgentCore│
                       │ Memory  │
                       └─────────┘
```

## Repository Structure

```
camila-practice-speaking/
├── cdk-infra/                          # AWS CDK Infrastructure
│   ├── app.py                          # CDK entry point
│   ├── cdk.json                        # CDK configuration
│   ├── requirements.txt                # CDK dependencies
│   ├── practice_speaking_stack/        # Main stack
│   ├── agentcore/                      # AgentCore constructs
│   │   ├── agentcore_memory.py         # Memory with LearningProgress + StudentPreferences
│   │   ├── agentcore_role.py           # IAM role with permissions
│   │   ├── agentcore_deployment.py     # Runtime deployment
│   │   ├── agent_code/                 # Agent Python code
│   │   │   ├── practice_speaking_agent.py  # Main agent with system prompt
│   │   │   └── search_knowledge_base.py    # KB retrieval tool
│   │   └── scripts/
│   │       └── create_deployment_package.sh
│   ├── knowledge_bases/                # Bedrock KB construct
│   ├── databases/                      # DynamoDB tables
│   └── lambdas/                        # Lambda functions
│       └── s2s_handler/                # Nova Sonic streaming handler
├── python-server/                      # Original WebSocket server (reference)
│   └── ...
├── react-client/                       # Web client
│   └── ...
├── static/                             # Images and assets
├── README.md                           # This file
├── CLAUDE.md                           # Project instructions for Claude Code
├── LICENSE                             # MIT-0 License
├── CODE_OF_CONDUCT.md                  # Code of Conduct
└── CONTRIBUTING.md                     # Contribution guidelines
```

## Prerequisites

- **AWS Account** with Bedrock access (Claude Sonnet 4, Nova Sonic, Titan Embeddings)
- **AWS CLI** configured with credentials
- **Python 3.11+**
- **Node.js 18+** (for CDK)
- **uv** package manager ([installation guide](https://docs.astral.sh/uv/getting-started/installation/))

## Quick Start

### 1. Deploy Infrastructure with CDK

```bash
cd cdk-infra

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Bootstrap CDK (first time only)
cdk bootstrap

# Deploy infrastructure
cdk deploy

# Note the outputs:
# - StoriesBucketName: S3 bucket for uploading PDFs
# - AgentRuntimeArn: AgentCore Runtime ARN
# - MemoryId: Memory ID
```

### 2. Upload Stories to Knowledge Base

Download free English learning stories and upload to S3:

```bash
# Example: Download "The Gift of the Magi" by O. Henry
curl -o gift-of-the-magi.pdf "https://americanliterature.com/short-story-library/o-henry/the-gift-of-the-magi"

# Upload to S3 bucket (get bucket name from CDK outputs)
aws s3 cp gift-of-the-magi.pdf s3://<StoriesBucketName>/

# Sync Knowledge Base (get KB ID from SSM)
KB_ID=$(aws ssm get-parameter --name /practice-speaking/knowledge-base/kb-id --query 'Parameter.Value' --output text)
aws bedrock-agent start-ingestion-job --knowledge-base-id $KB_ID --data-source-id <DATA_SOURCE_ID>
```

### 3. Get Memory Strategy IDs (Post-Deploy)

After deployment, retrieve strategy IDs and update AgentCore Runtime:

```bash
# Get Memory ID
MEMORY_ID=$(aws ssm get-parameter --name /practice-speaking/agentcore/memory-id --query 'Parameter.Value' --output text)

# Get strategy IDs from Memory
aws bedrock-agent-runtime get-memory --memory-id $MEMORY_ID

# Update Runtime environment variables with strategy IDs
# (Currently using placeholders - update via console or CLI)
```

### 4. Test the Agent (Coming Soon)

Deploy Lambda S2S Handler and React frontend (Phase 3-6):

```bash
# Lambda deployment
cd cdk-infra
cdk deploy  # Phases 3-6

# Frontend setup
cd react-client
npm install
export REACT_APP_WEBSOCKET_URL='<WebSocket_URL_from_CDK_outputs>'
npm start
```

## How It Works

### 1. Student Starts Session
- Opens React app → clicks "Start Session"
- WebSocket connects to API Gateway → Lambda → Nova Sonic S2S

### 2. Conversation Flow
- Student speaks in English (audio streamed to Nova Sonic)
- Nova Sonic emits **textOutput** events (transcribed speech)
- Lambda extracts text → invokes **AgentCore Runtime**
- AgentCore checks **Memory** for student's name, progress, last lesson
- AgentCore uses **search_knowledge_base** tool if story context needed
- Agent responds with: encouragement + correction (grammar OR pronunciation) + follow-up question
- Response streamed back as audio via Nova Sonic

### 3. Memory Tracking
AgentCore Memory stores:
- **LearningProgress** (semantic memory): lessons completed, vocabulary learned, corrections given, skill improvements
- **StudentPreferences** (user preference memory): name, learning goals, English level, favorite topics

### 4. Session End
- Student says "I'm done"
- Agent gives 5-star rating (1=difficult to 5=fluent)
- Stores today's progress in memory
- Next session: "Welcome back, [Name]! Last time you practiced [story]..."

## System Prompt Highlights

The agent follows a **pedagogical structure**:
- ✅ Encourages first, then corrects (only one correction at a time)
- ✅ Specific feedback: "'th' in 'think' is soft, tongue between teeth"
- ✅ Student retries the corrected word/sentence
- ✅ Tracks improvements over time: "Last week 'th' sounds were hard, now much better!"
- ✅ Uses student's name consistently
- ✅ References past lessons and vocabulary

Example correction:
```
Student: "The island was very danger-oss."
Agent: "You're close! The word is 'dangerous'—it's pronounced 'DAIN-jer-uhs.' Let's say it together."
```

## CDK Infrastructure Components

### Phase 1: Infrastructure Setup ✅
- DynamoDB table for WebSocket sessions

### Phase 2: AgentCore Runtime + Memory ✅
- **AgentCore Memory**: 2 strategies (LearningProgress + StudentPreferences), 3-day TTL
- **Knowledge Base**: S3 bucket + OpenSearch Serverless + Bedrock KB + Titan Embeddings V2
- **AgentCore Runtime**: Python 3.11, Strands Agent, search_knowledge_base tool
- **IAM Roles**: Permissions for Memory, KB, Bedrock models

### Phase 3: Lambda S2S Handler ✅
- Lambda Function URL with Response Streaming
- S2S session manager (bidirectional streaming with Nova Sonic)
- Invokes AgentCore Runtime on textOutput events
- Story context loading from S3

### Phase 4: Frontend (In Progress)
- React app with microphone streaming
- Real-time audio playback via Function URL
- Cognito authentication
- Story catalog UI

## Recommended Stories for Practice

Free stories from [American Literature](https://americanliterature.com/short-story-library):

**Quick Reads (< 5 minutes):**
- "The Story of An Hour" - Kate Chopin
- "Thank You, M'am" - Langston Hughes
- "The Little Match Girl" - Hans Christian Andersen
- "The Tortoise and the Hare" - Aesop

**Intermediate (5-10 minutes):**
- "The Gift of the Magi" - O. Henry
- "The Tell-Tale Heart" - Edgar Allan Poe

**Project Gutenberg Classics:**
- "Alice's Adventures in Wonderland" - Lewis Carroll (ID: 11)
- "A Room with a View" - E. M. Forster (ID: 2641)

## Known Issues

- **Strategy IDs**: Must be manually retrieved post-deployment and updated in Runtime environment variables
- **Browser Support**: Chrome/Chromium only (requires 16kHz audio streaming)
- **State Management**: Refresh page after frequent start/stop actions

## Cost Estimate

**Monthly cost (moderate usage: ~100 sessions/day, 5 min avg)**:
- Lambda S2S Handler: ~$15
- AgentCore Runtime: ~$50
- AgentCore Memory: ~$5
- Knowledge Base (OpenSearch Serverless): ~$25
- Nova Sonic inference: Variable based on usage
- API Gateway WebSocket: ~$10
- CloudFront + S3: ~$5
- **Total: ~$110-130/month** (excluding Nova Sonic inference)

## Migration to AppSync Events (Recommended)

After testing the AWS official example [sample-serverless-nova-sonic-chat](https://github.com/aws-samples/sample-serverless-nova-sonic-chat), we've identified a **better architecture** for this project:

### Why AppSync Events?

**Current Architecture Issues:**
- ❌ Lambda has 15-minute timeout limit
- ❌ Requires experimental SDK (`aws_sdk_bedrock_runtime`)
- ❌ Manual WebSocket management
- ❌ No automatic resume for long sessions

**AppSync Events Benefits:**
- ✅ **Sessions up to 8 hours** (with automatic resume every 8 minutes)
- ✅ **Official SDK** (`@aws-sdk/client-bedrock-runtime`)
- ✅ **Managed WebSocket** infrastructure (no manual management)
- ✅ **AWS validated pattern** (official sample code)
- ✅ **Lower operational complexity**

### Reference Implementation

We successfully deployed and tested the official AWS example:
```bash
# Cloned and deployed in: ../sample-serverless-nova-sonic-chat/
# Stack: ServerlessNovaSonicChatStack
# Frontend URL: https://95pkb2d6g0.execute-api.us-east-1.amazonaws.com
# Deployed using Finch (open-source Docker alternative)
```

See `../MIGRATION_PLAN.md` for detailed migration steps to adapt this project to AppSync Events architecture.

---

## Resources

- [Amazon Nova Sonic User Guide](https://docs.aws.amazon.com/nova/latest/userguide/speech.html)
- [Amazon Bedrock AgentCore Documentation](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore.html)
- [AWS Official Example: Serverless Nova Sonic Chat](https://github.com/aws-samples/sample-serverless-nova-sonic-chat) ⭐ **Recommended architecture**
- [Blog Post: Mejora tu English Speaking con Amazon Nova Sonic y RAG](https://dev.to/camila_hinojosa_anez/mejora-tu-english-speaking-con-amazon-nova-sonic-y-rag-3gd1)
- [Strands Agents Guide](https://community.aws/content/2xCUnoqntk2PnWDwyb9JJvMjxKA/step-by-step-guide-setting-up-a-strands-agent-with-aws-bedrock)

---

## Contributing

Contributions are welcome! See [CONTRIBUTING](CONTRIBUTING.md) for more information.

---

## Security

If you discover a potential security issue in this project, notify AWS/Amazon Security via the [vulnerability reporting page](http://aws.amazon.com/security/vulnerability-reporting/). Please do **not** create a public GitHub issue.

---

## License

This library is licensed under the MIT-0 License. See the [LICENSE](LICENSE) file for details.
