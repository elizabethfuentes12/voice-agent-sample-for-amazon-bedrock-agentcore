# Voice Agent with Amazon Nova Sonic (PRODUCTION)

> **✅ PRODUCTION VERSION** - Serverless deployment ready for production use.  
> For local development/testing, see [voice-agent-with-pipecat](../voice-agent-with-pipecat/).  
> For comparison, see [../README.md](../README.md).

Interactive English conversation practice powered by **Amazon Nova Sonic** (speech-to-speech), **Amazon Bedrock AgentCore Runtime**, and **RAG** with Bedrock Knowledge Bases.

**Use Case:** Production deployments with serverless Lambda, auto-scaling, and AWS-native architecture

**Author:** [Camila Hinojosa](https://github.com/camila-hinojosa-anez)  
**Blog Post:** [Mejora tu English Speaking con Amazon Nova Sonic y RAG](https://dev.to/camila_hinojosa_anez/mejora-tu-english-speaking-con-amazon-nova-sonic-y-rag-3gd1)  
**Dev.to Profile:** [camila_hinojosa_anez](https://dev.to/camila_hinojosa_anez)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![AWS CDK](https://img.shields.io/badge/AWS%20CDK-2.253.1-FF9900?logo=amazon-aws) ![Nova Sonic](https://img.shields.io/badge/Amazon-Nova%20Sonic-01A88D) ![AgentCore](https://img.shields.io/badge/Bedrock-AgentCore-01A88D) ![License](https://img.shields.io/badge/License-MIT--0-green)

---

## Overview

Personalized English tutor that **remembers your progress** across sessions. Practice conversations about stories with real-time pronunciation feedback, grammar corrections, and progress tracking.

**Key Features:**
- ✅ Real-time bidirectional audio streaming (Amazon Nova Sonic)
- ✅ Persistent student memory (name, vocabulary, corrections, progress)
- ✅ Story-based conversation practice with RAG
- ✅ Grammar and pronunciation corrections (one at a time)
- ✅ 5-star rating system with detailed feedback
- ✅ Production-grade security (Cognito + IAM authentication)

---

## Architecture

![Architecture Diagram](./docs/imgs/architecture.png)

### Tech Stack

| Component | Service | Purpose |
|-----------|---------|---------|
| **S2S Model** | Amazon Nova Sonic | Bidirectional speech-to-speech streaming |
| **Agent Runtime** | Bedrock AgentCore | English tutor with Strands framework |
| **Memory** | Bedrock AgentCore Memory | Persistent student progress tracking |
| **RAG** | Bedrock Knowledge Base | Story catalog with semantic search |
| **Streaming** | Lambda Response Streaming | Real-time audio handling (15 min timeout) |
| **Auth** | Cognito User Pool + Identity Pool | Email/password + IAM credentials |
| **Frontend** | React + CloudFront (planned) | Web UI with microphone |

---

## Repository Structure

```
voice-agent-sample-for-amazon-bedrock-agentcore/
├── cdk-infra/                          # AWS CDK Infrastructure (Python)
│   ├── 01-kb-stack/                    # Stack 01: Knowledge Base + S3
│   ├── 02-agentcore-stack/             # Stack 02: AgentCore Runtime + Memory
│   ├── 03-lambda-websocket-stack/      # Stack 03: Lambda + Cognito
│   ├── stacks/                         # Stack definitions
│   │   ├── kb_stack.py
│   │   ├── agentcore_stack.py
│   │   └── lambda_websocket_stack.py
│   ├── agentcore/                      # AgentCore constructs
│   │   ├── agentcore_memory.py         # Memory with 2 strategies
│   │   ├── agentcore_role.py           # IAM permissions
│   │   ├── agentcore_deployment.py     # Runtime deployment
│   │   └── agent_code/
│   │       ├── practice_speaking_agent.py  # Strands agent + system prompt
│   │       └── search_knowledge_base.py    # KB retrieval tool
│   ├── lambdas/                        # Lambda functions
│   │   └── s2s_handler/                # Nova Sonic streaming handler
│   ├── knowledge_bases/                # KB construct
│   ├── databases/                      # DynamoDB tables
│   └── scripts/
│       └── security-check.sh           # Pre-deployment validation
├── docs/                               # Documentation + diagrams
├── stories/                            # Sample stories for practice
├── notebooks/                          # Testing notebooks
└── test-nova-sonic-local/              # Local Nova Sonic testing

<system-reminder>
The user sent a new message while you were working:
el nombre del repo en la descripcion y todo lo que hay aqui esta mal ese es el repo de referencia https://github.com/aws-samples/sample-serverless-nova-sonic-chat que fue la base pero no tiene por que ser nombrado en este proyecto. hay que hacerlo sin mencionar nada del otro ese es para refencia

IMPORTANT: After completing your current task, you MUST address the user's message above. Do not ignore it.
</system-reminder>
```

---

## Deployed Stacks

| Stack | Description | Status |
|-------|-------------|--------|
| **PracticeSpeaking-KB-dev** | Knowledge Base with story catalog (S3 backend) | ✅ Deployed |
| **PracticeSpeaking-AgentCore-dev** | AgentCore Runtime + Memory for student progress | ✅ Deployed |
| **PracticeSpeaking-LambdaStreaming-dev** | Lambda + Cognito for secure Nova Sonic streaming | ✅ Deployed |

---

## Quick Start

### Prerequisites

- AWS account with Bedrock, Lambda, Cognito access
- AWS CLI configured: `aws configure`
- Node.js (for CDK CLI): `npm install -g aws-cdk`
- Python 3.12+
- Bootstrap CDK: `cdk bootstrap aws://ACCOUNT_ID/us-east-1`

### Deploy

```bash
# 1. Clone repository
git clone https://github.com/elizabethfuentes12/voice-agent-sample-for-amazon-bedrock-agentcore
cd voice-agent-sample-for-amazon-bedrock-agentcore/cdk-infra

# 2. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set allowed origins (required for Stack 03)
export ALLOWED_ORIGINS="http://localhost:3000"  # For development
# For production: export ALLOWED_ORIGINS="https://yourdomain.com"

# 5. Run security validation
./scripts/security-check.sh

# 6. Deploy all stacks
cdk deploy --all --require-approval never
```

**Duration:** ~10-15 minutes

**What gets deployed:**
- ✅ Knowledge Base with S3 backend for stories
- ✅ AgentCore Memory (2 strategies: LearningProgress + StudentPreferences)
- ✅ AgentCore Runtime with English tutor agent
- ✅ Lambda Function URL with Response Streaming
- ✅ Cognito User Pool + Identity Pool
- ✅ DynamoDB table for WebSocket session tracking
- ✅ IAM roles and SSM parameters

### Cleanup

```bash
cd cdk-infra
source .venv/bin/activate
cdk destroy --all --force
```

---

## System Prompt Philosophy

### Teaching Approach

**ONE QUESTION AT A TIME:**
- Ask ONLY ONE question per turn
- STOP talking after asking
- WAIT for student response
- Keep responses SHORT (10-20 words max)

**Corrections (one at a time):**
- Grammar OR pronunciation (never both)
- Start with encouragement: "Good thought!", "You're close!"
- Be specific: "'th' in 'think' is soft—tongue between teeth"
- Ask student to retry

**Memory Integration:**
- Uses student's name consistently
- References progress: "Last week 'th' sounds were hard, now much better!"
- Suggests next lessons based on completed stories

**Example:**
```
Student: "The island was very danger-oss."
Agent: "You're close! The word is 'dangerous'—pronounced 'DAIN-jer-uhs.' Let's say it together."
```

---

## Security

✅ **Cognito User Pool** - Email + strong password authentication  
✅ **Cognito Identity Pool** - AWS credentials for authenticated users  
✅ **IAM Authentication** - Lambda Function URL requires AWS Signature V4  
✅ **CORS Restrictions** - No wildcards, must specify frontend domains  
✅ **Least Privilege** - Users can only invoke Lambda, nothing else

See [Stack 03 SECURITY.md](./cdk-infra/03-lambda-websocket-stack/SECURITY.md) for authentication flow and frontend integration guide.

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

⚠️ **Use headset** - PyAudio has echo issues with speakers

### Validate Security

```bash
cd cdk-infra
./scripts/security-check.sh
```

---

## Cost Estimate

**Monthly cost for 1,000 users (10 sessions each):**

| Service | Cost |
|---------|------|
| Nova Sonic (10 min sessions) | ~$40 |
| AgentCore Runtime | ~$20 |
| Lambda Response Streaming | ~$10 |
| Knowledge Base | ~$8 |
| Cognito | Free (< 50K MAUs) |
| DynamoDB | < $1 |
| **Total** | **~$80/month** |

---

## Story Recommendations

Free stories from [American Literature](https://americanliterature.com/short-story-library):

**Quick Reads (< 5 minutes):**
- "The Story of An Hour" - Kate Chopin
- "Thank You, M'am" - Langston Hughes
- "The Little Match Girl" - Hans Christian Andersen

**Intermediate (5-10 minutes):**
- "The Gift of the Magi" - O. Henry
- "The Tell-Tale Heart" - Edgar Allan Poe

Upload stories to S3 after deployment:
```bash
BUCKET=$(aws ssm get-parameter --name /practice-speaking-v2/knowledge-base/stories-bucket --query 'Parameter.Value' --output text)
aws s3 cp stories/ s3://$BUCKET/ --recursive
```

---

## Troubleshooting

### "ALLOWED_ORIGINS not set"

**Solution:**
```bash
export ALLOWED_ORIGINS="http://localhost:3000"
cdk deploy
```

### "Missing Authentication Token" (Lambda 403)

**Cause:** Frontend not signing requests with AWS Signature V4

**Solution:** See [SECURITY.md](./cdk-infra/03-lambda-websocket-stack/SECURITY.md) for authentication flow

### Memory not persisting

**Cause:** Memory takes ~2 minutes to index after first event

**Solution:** Wait 2 minutes after first session, then test again

---

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## Security

If you discover a security issue, notify AWS/Amazon Security via the [vulnerability reporting page](http://aws.amazon.com/security/vulnerability-reporting/). Do **not** create a public GitHub issue.

---

## License

This project is licensed under the MIT-0 License. See the [LICENSE](LICENSE) file for details.

---

## References

- [Amazon Nova Sonic Documentation](https://docs.aws.amazon.com/nova/latest/userguide/what-is-nova.html)
- [AgentCore Memory API](https://docs.aws.amazon.com/bedrock-agentcore/latest/APIReference/API_Memory.html)
- [Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html)
- [Lambda Response Streaming](https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html)
- [Cognito Identity Pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-identity.html)
