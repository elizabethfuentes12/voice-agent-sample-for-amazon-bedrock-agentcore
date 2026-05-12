# Voice Agent Samples for Amazon Bedrock AgentCore

Two implementations of an interactive English conversation practice application powered by Amazon Bedrock AgentCore Runtime and RAG with Bedrock Knowledge Bases.

**Author:** [Camila Hinojosa](https://github.com/camila-hinojosa-anez)  
**Blog Post:** [Mejora tu English Speaking con Amazon Nova Sonic y RAG](https://dev.to/camila_hinojosa_anez/mejora-tu-english-speaking-con-amazon-nova-sonic-y-rag-3gd1)  
**Dev.to Profile:** [camila_hinojosa_anez](https://dev.to/camila_hinojosa_anez)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![AWS CDK](https://img.shields.io/badge/AWS%20CDK-2.253.1-FF9900?logo=amazon-aws) ![AgentCore](https://img.shields.io/badge/Bedrock-AgentCore-01A88D) ![License](https://img.shields.io/badge/License-MIT--0-green)

---

## Projects

This repository contains three implementations:

| Project | Description | Stack | Purpose |
|---------|-------------|-------|---------|
| [voice-agent-with-pipecat](./voice-agent-with-pipecat/) | **DEVELOPMENT** - Local testing with **AgentCore** (Memory + KB) using FREE Whisper + Coqui TTS | ![Pipecat](https://img.shields.io/badge/Pipecat-FREE-00D084) ![AgentCore](https://img.shields.io/badge/AgentCore-01A88D) ![Local](https://img.shields.io/badge/Local-Dev-blue) | **Start here** - Test locally first |
| [voice-agent-with-nova-sonic](./voice-agent-with-nova-sonic/) | **PRODUCTION** - Serverless with **AgentCore** (Memory + KB) using **Nova Sonic** S2S | ![Nova Sonic](https://img.shields.io/badge/Amazon-Nova%20Sonic-01A88D) ![AgentCore](https://img.shields.io/badge/AgentCore-01A88D) ![Lambda](https://img.shields.io/badge/AWS-Lambda-ED7100) ![Production](https://img.shields.io/badge/Production-Ready-green) | Deploy to AWS after testing |
| [voice-agent-with-pipecat-original](./voice-agent-with-pipecat-original/) | **REFERENCE** - Original Pipecat + Nova Sonic by Camila Hinojosa (no AgentCore) | ![Pipecat](https://img.shields.io/badge/Pipecat-FREE-00D084) ![Nova Sonic](https://img.shields.io/badge/Nova%20Sonic-01A88D) ![Reference](https://img.shields.io/badge/Reference-gray) | Learn Pipecat basics |

### Recommended Workflow

**1. Start with Pipecat (Development)** → `voice-agent-with-pipecat`
  - ✅ Test AgentCore locally without deploying
  - ✅ FREE audio processing (Whisper + Coqui TTS)
  - ✅ Validate agent responses and memory
  - ✅ Based on [pipecat-nova-sonic-starter](https://github.com/camila-hinojosa-anez/pipecat-nova-sonic-starter) by [Camila Hinojosa](https://github.com/camila-hinojosa-anez)
  - ✅ Learn how the audio pipeline works

**2. Deploy to Production** → `voice-agent-with-nova-sonic`
  - ✅ Serverless Lambda architecture
  - ✅ Auto-scaling
  - ✅ Built-in audio processing (Nova Sonic S2S)
  - ✅ Lower operational overhead

---

## Visual Comparison

```mermaid
graph TB
    subgraph Original["Camila's Original (Reference)"]
        B1[Browser] --> P1[Pipecat]
        P1 --> N1[Nova Sonic S2S]
        N1 --> P1
        P1 --> B1
    end
    
    subgraph Dev["Development Version (Test Locally)"]
        B2[Browser] --> P2[Pipecat]
        P2 --> W[Whisper FREE]
        W --> AC1[AgentCore]
        AC1 --> M1[Memory]
        AC1 --> KB1[Knowledge Base]
        AC1 --> C[Coqui FREE]
        C --> P2
        P2 --> B2
    end
    
    subgraph Prod["Production Version (Deploy)"]
        B3[Browser] --> L[Lambda]
        L --> N2[Nova Sonic S2S]
        N2 --> AC2[AgentCore]
        AC2 --> M2[Memory]
        AC2 --> KB2[Knowledge Base]
        AC2 --> N2
        N2 --> L
        L --> B3
    end
    
    style Original fill:#f9f9f9
    style Dev fill:#e3f2fd
    style Prod fill:#e8f5e9
    style N1 fill:#FF9900
    style N2 fill:#FF9900
    style W fill:#00D084
    style C fill:#00D084
    style AC1 fill:#01A88D
    style AC2 fill:#01A88D
```

## Architecture Comparison

### Voice Agent with Nova Sonic

**Best for:** Simple deployments, serverless architecture, AWS-native solution

```mermaid
graph TB
    Frontend[Frontend Web App]
    Lambda[Lambda Function URL<br/>Response Streaming]
    NovaSonic[Amazon Nova Sonic<br/>S2S Model]
    AgentCore[AgentCore Runtime<br/>English Tutor Agent]
    Memory[AgentCore Memory<br/>Student Progress]
    KB[Knowledge Base<br/>Story Catalog]
    
    Frontend -->|Audio Stream| Lambda
    Lambda -->|Bidirectional Audio| NovaSonic
    NovaSonic -->|textOutput events<br/>user transcript| AgentCore
    AgentCore -->|retrieve/store| Memory
    AgentCore -->|query stories| KB
    AgentCore -->|agent response text| NovaSonic
    NovaSonic -->|audio chunks| Lambda
    Lambda -->|Audio Stream| Frontend
    
    style NovaSonic fill:#FF9900
    style AgentCore fill:#01A88D
    style Memory fill:#01A88D
    style KB fill:#01A88D
```

**Key Features:**
- ✅ Fully serverless (Lambda Response Streaming)
- ✅ Single AWS service for S2S (Nova Sonic)
- ✅ IAM authentication with Cognito
- ✅ 15-minute conversation timeout
- ✅ Simple deployment with CDK

### Voice Agent with Pipecat

**Best for:** Cost-optimized operation, modular audio pipeline, better turn-taking

**Based on:** [pipecat-nova-sonic-starter](https://github.com/camila-hinojosa-anez/pipecat-nova-sonic-starter) by Camila Hinojosa

```mermaid
graph TB
    Frontend[Frontend Web App]
    Daily[Daily.co WebRTC<br/>FREE tier]
    PipecatBot[Pipecat Bot<br/>Docker Container]
    Whisper[Whisper STT<br/>FREE self-hosted]
    AgentCore[AgentCore Runtime<br/>English Tutor Agent]
    Memory[AgentCore Memory<br/>Student Progress]
    KB[Knowledge Base<br/>Story Catalog]
    Coqui[Coqui TTS<br/>FREE opensource]
    
    Frontend -->|Audio Stream| Daily
    Daily -->|WebRTC| PipecatBot
    PipecatBot -->|Audio| Whisper
    Whisper -->|Text transcript| AgentCore
    AgentCore -->|retrieve/store| Memory
    AgentCore -->|query stories| KB
    AgentCore -->|Agent response text| Coqui
    Coqui -->|Audio| PipecatBot
    PipecatBot -->|WebRTC| Daily
    Daily -->|Audio Stream| Frontend
    
    style Whisper fill:#00D084
    style Coqui fill:#00D084
    style Daily fill:#00D084
    style AgentCore fill:#01A88D
    style Memory fill:#01A88D
    style KB fill:#01A88D
```

**Key Features:**
- ✅ **Nearly FREE**: Only AgentCore is paid (~$20/month), STT/TTS are free
- ✅ **Cloud-agnostic**: Pipecat is opensource, works anywhere
- ✅ **Modular providers**: Swap STT/TTS without changing code
- ✅ **Daily.co transport**: WebRTC audio with built-in VAD (10K min/month free)
- ✅ **Better turn-taking**: Purpose-built for voice conversations

**This Implementation (FREE tier optimized):**
- **STT**: Whisper base.en (self-hosted, FREE)
- **TTS**: Coqui TTS p335 voice (opensource, FREE)
- **Transport**: Daily.co (10K min/month FREE tier)
- **Compute**: ECS Fargate (~$20/month for 1 task)

**Alternative Paid Providers (for lower latency):**
- **STT**: Deepgram (~$18/month), AssemblyAI, AWS Transcribe, Azure, Google
- **TTS**: Cartesia (~$20/month), ElevenLabs, PlayHT, Azure
- **Compute**: Kubernetes, Fly.io, Railway, Docker (any platform)

---

## Common Features

Both implementations share:

- **AgentCore Runtime** - Serverless agent with Strands framework
- **AgentCore Memory** - Persistent student progress tracking (name, vocabulary, corrections)
- **Bedrock Knowledge Base** - Story catalog with RAG
- **System Prompt** - English tutor with pedagogical rules
- **Production Security** - IAM authentication, CORS restrictions
- **AWS CDK Infrastructure** - Infrastructure as code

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

### Optional (for local Pipecat testing)

- **Daily.co account** (FREE tier: 10K min/month)
- **System dependencies** (macOS):
  ```bash
  brew install portaudio ffmpeg
  ```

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

### Step 1: 🧪 Test Locally (Pipecat)

**Start here** - Test without deploying anything:

```bash
cd voice-agent-with-pipecat

# Configure AWS credentials
aws configure
# Or: aws sso login

# Run local test
python bot.py
```

**This will:**
- ✅ Test AgentCore connection
- ✅ Verify Memory persistence
- ✅ Validate Knowledge Base access
- ✅ Show next steps for full audio pipeline

**Based on:** [pipecat-nova-sonic-starter](https://github.com/camila-hinojosa-anez/pipecat-nova-sonic-starter) by [Camila Hinojosa](https://github.com/camila-hinojosa-anez)

**Note:** Requires AWS credentials but uses existing deployed resources (KB, AgentCore, Memory shared with Nova Sonic version)

### Step 2: 🚀 Deploy to Production (Nova Sonic)

After testing locally, deploy the serverless production version:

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

## Cost Considerations

### Development Version (Pipecat)
- **FREE** - Whisper and Coqui TTS run locally
- **AWS costs** - Only when deployed resources are used:
  - AgentCore Runtime: ~$20/month
  - Knowledge Base: ~$8/month
  - **Total:** ~$28/month (if infrastructure is deployed)

### Production Version (Nova Sonic)
- **AWS costs:**
  - AgentCore Runtime: ~$20/month
  - Knowledge Base: ~$8/month
  - Nova Sonic S2S: ~$40/month (for 1,000 users, 10 sessions, 10 min each)
  - Lambda: ~$10/month
  - **Total:** ~$78/month

**Note:** Costs are estimates for moderate usage. See [AWS Pricing Calculator](https://calculator.aws/) for detailed estimates.

---

## When to Use Each

### Use Nova Sonic if you want:
- ✅ Fastest deployment (serverless, no containers)
- ✅ Lower operational complexity
- ✅ AWS-native solution without external dependencies
- ✅ Pay-per-use pricing model
- ✅ Adequate turn-taking for most use cases

### Use Pipecat if you want:
- ✅ **60% lower cost** (~$50/month vs ~$80/month with free STT/TTS)
- ✅ Better turn-taking and interruption handling
- ✅ Modular audio pipeline (swap STT/TTS providers)
- ✅ WebRTC support for browser integration
- ✅ Production-grade conversation quality
- ✅ Option to upgrade to paid providers for lower latency

---

## Cost Comparison

**Core Components (ALL versions use these):**
- **[AgentCore Runtime](https://aws.amazon.com/bedrock/pricing/)** (~$20/month) - English tutor agent with Strands framework
- **[AgentCore Memory](https://aws.amazon.com/bedrock/pricing/)** (Included) - Persistent student progress tracking
- **[Knowledge Base](https://aws.amazon.com/bedrock/pricing/)** (~$8/month) - Story catalog with RAG
- **[Cognito](https://aws.amazon.com/cognito/pricing/)** (FREE < 50K users) - Authentication

**Variable Costs (per 1,000 users, 10 sessions each, 10 min/session):**

| Component | Nova Sonic Version | Pipecat FREE | Pipecat Paid |
|-----------|-------------------|--------------|--------------|
| **Audio Framework** | [Nova Sonic](https://aws.amazon.com/bedrock/pricing/) | [Pipecat](https://github.com/pipecat-ai/pipecat) ✅ FREE | [Pipecat](https://github.com/pipecat-ai/pipecat) ✅ FREE |
| **STT** | Nova Sonic S2S: ~$40 | [Whisper](https://github.com/openai/whisper) ✅ FREE | [Deepgram](https://deepgram.com/pricing): ~$18 |
| **TTS** | Included in Nova Sonic | [Coqui TTS](https://github.com/coqui-ai/TTS) ✅ FREE | [Cartesia](https://cartesia.ai/pricing): ~$20 |
| **WebRTC** | N/A | [Daily.co](https://www.daily.co/pricing) ✅ FREE | [Daily.co](https://www.daily.co/pricing) ✅ FREE |
| **Compute** | [Lambda](https://aws.amazon.com/lambda/pricing/): ~$10 | Docker (any platform): varies | Docker (any platform): varies |
| **Subtotal** | **~$50/month** | **~$0/month** + compute | **~$38/month** + compute |
| **Total (with core)** | **~$78/month** | **~$28/month** + compute 🎉 | **~$66/month** + compute |

**Key Differences:**
- **Nova Sonic**: All-in-one S2S service (STT + TTS bundled), AWS Lambda serverless
- **Pipecat FREE**: Self-hosted Whisper + Coqui TTS (completely FREE for STT/TTS), cloud-agnostic
- **Pipecat Paid**: Cloud STT/TTS providers for lower latency, modular pipeline, cloud-agnostic

**Compute Notes:**
- Nova Sonic uses AWS Lambda (serverless, ~$10/month included above)
- Pipecat can run on any Docker platform: AWS ECS (~$20/month), Fly.io (~$5/month), Railway (~$5/month), or self-hosted (FREE)

*Note: Actual costs vary based on usage patterns, provider selection, and AWS region. Pricing links above for reference.*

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

### Port Already in Use (Pipecat local)

**Error:** `Address already in use: 7860`

**Solution:**
```bash
# Find and kill the process
lsof -ti:7860 | xargs kill -9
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

### Nova Sonic Version
- [Amazon Nova Sonic Documentation](https://docs.aws.amazon.com/nova/latest/userguide/what-is-nova.html)
- [Lambda Response Streaming](https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html)

### Pipecat Version
- [Pipecat Framework](https://github.com/pipecat-ai/pipecat) - Opensource voice agent framework
- [Pipecat Documentation](https://docs.pipecat.ai/) - Official docs
- [Pipecat Nova Sonic Starter](https://github.com/camila-hinojosa-anez/pipecat-nova-sonic-starter) - By Camila Hinojosa (basis for this implementation)
- [Daily.co](https://www.daily.co/) - WebRTC infrastructure
- [Deepgram](https://deepgram.com/) - STT provider
- [Cartesia](https://cartesia.ai/) - Low-latency TTS provider

### Common
- [AgentCore Memory API](https://docs.aws.amazon.com/bedrock-agentcore/latest/APIReference/API_Memory.html)
- [Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html)
- [Cognito Identity Pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-identity.html)
