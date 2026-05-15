# Practice Speaking with Amazon Nova Sonic

Interactive English conversation practice powered by **Amazon Nova Sonic** (speech-to-speech), **Amazon Bedrock AgentCore**, and **RAG** with Bedrock Knowledge Bases.

**Authors:** [Camila Hinojosa](https://www.linkedin.com/in/camila-hinojosa-anez) & [Elizabeth Fuentes](https://www.linkedin.com/in/lizfue/)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178C6?logo=typescript&logoColor=white) ![AWS CDK](https://img.shields.io/badge/AWS%20CDK-2.x-FF9900?logo=amazon-aws) ![Nova Sonic](https://img.shields.io/badge/Amazon-Nova%20Sonic-01A88D) ![AgentCore](https://img.shields.io/badge/Bedrock-AgentCore-01A88D) ![License](https://img.shields.io/badge/License-MIT--0-green)

---

## Overview

Personalized English tutor that **remembers your progress** across sessions. Practice conversations about stories with real-time pronunciation feedback, grammar corrections, and progress tracking.

**Key Features:**
- ✅ Real-time bidirectional audio streaming (Amazon Nova Sonic S2S)
- ✅ Persistent student memory (name, vocabulary, corrections, progress)
- ✅ Story-based conversation practice with RAG (34 English learning stories)
- ✅ Grammar and pronunciation corrections (one at a time)
- ✅ Serverless architecture with Next.js frontend
- ✅ Production-grade security (Cognito authentication)
- ✅ TypeScript implementation of AgentCore Memory

---

## How It Works

Student flow from authentication to persistent memory:

![Student flow diagram showing authentication, bidirectional audio conversation with AI agent accessing memory database and story catalog, ending with persistent progress storage](./voice-agent-with-nova-sonic/images/flow-diagram.png)

---

## Architecture

![AWS architecture diagram showing three independent stacks: Stack 01 Knowledge Base with S3 and Bedrock KB, Stack 02 AgentCore Memory, Stack 03 Nova Sonic App with Cognito API Gateway Lambda AgentCore Runtime Nova Sonic AppSync and DynamoDB with color-coded data flows](./voice-agent-with-nova-sonic/images/architecture.gif)

### Three Independent Stacks

| Stack | Description | Key Services |
|-------|-------------|--------------|
| **[Stack 01: Knowledge Base](./voice-agent-with-nova-sonic/cdk-infra/01-kb-stack/)** | English practice stories with semantic search | S3 + Bedrock Knowledge Base |
| **[Stack 02: AgentCore Memory](./voice-agent-with-nova-sonic/cdk-infra/02-agentcore-stack/)** | Persistent student progress tracking | Bedrock AgentCore Memory |
| **[Stack 03: Nova Sonic App](./voice-agent-with-nova-sonic/cdk-infra/03-serverless-nova-sonic-app/)** | Complete serverless voice app | Cognito, Lambda, AgentCore Runtime, AppSync, DynamoDB |

---

## Key Technical Features

### Production-Ready TypeScript AgentCore Memory

Complete implementation with semantic search:

```typescript
import {
  BedrockAgentCoreClient,
  BatchCreateMemoryRecordsCommand,
  RetrieveMemoryRecordsCommand,
} from '@aws-sdk/client-bedrock-agentcore';

export class AgentCoreMemoryClient {
  async retrieveMemory(actorId: string, maxResults: number = 10) {
    const command = new RetrieveMemoryRecordsCommand({
      memoryId: process.env.MEMORY_ID,
      namespace: `/facts/${actorId}/`,
      searchCriteria: {
        searchQuery: 'student name learning progress conversation history',
        topK: maxResults,
      },
      maxResults,
    });
    return await this.client.send(command);
  }
}
```

See [Stack 03 README](./voice-agent-with-nova-sonic/cdk-infra/03-serverless-nova-sonic-app/README.md#memory-implementation) for complete implementation.

### Serverless Architecture

- **Lambda Response Streaming** - Real-time audio handling
- **API Gateway HTTP API** - RESTful endpoints
- **AppSync Events** - Bidirectional real-time updates
- **DynamoDB** - Session message history
- **Cognito** - User authentication

---

## Common Features

- **AgentCore Runtime** - Serverless agent with tool use
- **AgentCore Memory** - Persistent student progress (semantic search + preferences)
- **Bedrock Knowledge Base** - 34 English learning stories with RAG
- **System Prompt** - Pedagogical English tutor (one correction at a time)
- **AWS CDK Infrastructure** - Infrastructure as code (Python + TypeScript)

---

## Prerequisites

### Required

- **AWS Account** with access to:
  - Amazon Bedrock (AgentCore, Nova Sonic)
  - Lambda, S3, IAM, CloudFormation
- **AWS CLI** configured with credentials
  ```bash
  aws configure
  # Or use AWS SSO: aws sso login
  ```
- **Python 3.12+** installed
- **Node.js** (for AWS CDK)
  ```bash
  npm install -g aws-cdk
  ```
- **Git** for cloning the repository

### What is AWS CDK?

**AWS CDK (Cloud Development Kit)** is an Infrastructure as Code (IaC) framework that lets you define AWS resources using programming languages like Python.

**Why we use it:**
- ✅ Define infrastructure in Python (same language as our code)
- ✅ Type-safe and IDE-friendly
- ✅ Reusable constructs and patterns
- ✅ Automatic dependency management between resources
- ✅ Easy to version control and review

**Basic CDK commands:**
```bash
cdk deploy        # Deploy infrastructure to AWS
cdk destroy       # Delete all resources
cdk diff          # Show what will change
cdk synth         # Generate CloudFormation template
```

**What happens when you run `cdk deploy`:**
1. CDK synthesizes Python code into CloudFormation templates
2. CloudFormation creates AWS resources (Lambda, S3, etc.)
3. Resources are organized into "stacks" for easy management
4. All resources are tagged and trackable

**Learn more:** [AWS CDK Documentation](https://docs.aws.amazon.com/cdk/)

---

## Quick Start

### Deploy the Serverless App

```bash
cd voice-agent-with-nova-sonic/cdk-infra
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cdk deploy --all
```

**Deploys:**
- Knowledge Base (if not exists)
- AgentCore Runtime + Memory (if not exists)
- Lambda + Nova Sonic (production app)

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

### CDK Bootstrap Required

**Error:** `Stack could not be deployed because the environment is not bootstrapped`

**Solution:**
```bash
cdk bootstrap aws://ACCOUNT-ID/REGION
# Example: cdk bootstrap aws://123456789012/us-east-1
```

### AWS Credentials Not Found

**Error:** `Unable to locate credentials`

**Solution:**
```bash
# Configure AWS CLI
aws configure

# Or use AWS SSO
aws sso login
```

### Model Access Denied

**Error:** `Access denied to Amazon Bedrock model`

**Solution:**
1. Go to [AWS Console](https://console.aws.amazon.com/) → Bedrock
2. Click "Model access" (left sidebar)
3. Enable access to:
   - Amazon Nova Sonic (or Nova 2 Sonic)
   - Claude Sonnet 4 (for AgentCore)
   - Titan Embeddings V2 (for Knowledge Base)

### CDK Version Mismatch

**Error:** `Cloud assembly schema version mismatch`

**Solution:**
```bash
npm install -g aws-cdk@latest
pip install --upgrade aws-cdk-lib
```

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

- [Amazon Nova Sonic Documentation](https://docs.aws.amazon.com/nova/latest/userguide/what-is-nova.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [AgentCore Memory API](https://docs.aws.amazon.com/bedrock-agentcore/latest/APIReference/API_Memory.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [Lambda Response Streaming](https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
