# Voice Agent Samples for Amazon Bedrock AgentCore

Two implementations of an interactive English conversation practice application powered by Amazon Bedrock AgentCore Runtime and RAG with Bedrock Knowledge Bases.

**Author:** [Camila Hinojosa](https://github.com/camila-hinojosa-anez)  
**Blog Post:** [Mejora tu English Speaking con Amazon Nova Sonic y RAG](https://dev.to/camila_hinojosa_anez/mejora-tu-english-speaking-con-amazon-nova-sonic-y-rag-3gd1)  
**Dev.to Profile:** [camila_hinojosa_anez](https://dev.to/camila_hinojosa_anez)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![AWS CDK](https://img.shields.io/badge/AWS%20CDK-2.253.1-FF9900?logo=amazon-aws) ![AgentCore](https://img.shields.io/badge/Bedrock-AgentCore-01A88D) ![License](https://img.shields.io/badge/License-MIT--0-green)

---

## Projects

This repository contains two implementations of the same voice agent application using different audio streaming approaches:

| Project | Description | Stack | Status |
|---------|-------------|-------|--------|
| [voice-agent-with-nova-sonic](./voice-agent-with-nova-sonic/) | Voice agent using **Amazon Nova Sonic** for bidirectional speech-to-speech streaming | ![Nova Sonic](https://img.shields.io/badge/Amazon-Nova%20Sonic-01A88D) ![Lambda](https://img.shields.io/badge/AWS-Lambda-ED7100) | ✅ Ready to Deploy |
| [voice-agent-with-pipecat](./voice-agent-with-pipecat/) | Voice agent using **Pipecat** framework for modular audio pipeline with better turn-taking | ![Pipecat](https://img.shields.io/badge/Pipecat-Opensource-4A90E2) ![Bedrock](https://img.shields.io/badge/Amazon-Bedrock-01A88D) | ✅ Ready to Deploy |

---

## Architecture Comparison

### Voice Agent with Nova Sonic

**Best for:** Simple deployments, serverless architecture, AWS-native solution

```
Frontend → Lambda Function URL (Response Streaming)
              ↓ Bidirectional Audio Stream
           Nova Sonic (S2S Model)
              ↓ textOutput events (user transcript)
           AgentCore Runtime
              ↓ agent response text
           Nova Sonic (audio synthesis)
              ↓ audio chunks
           Frontend
```

**Key Features:**
- ✅ Fully serverless (Lambda Response Streaming)
- ✅ Single AWS service for S2S (Nova Sonic)
- ✅ IAM authentication with Cognito
- ✅ 15-minute conversation timeout
- ✅ Simple deployment with CDK

### Voice Agent with Pipecat

**Best for:** Production applications, better turn-taking, modular audio pipeline

**Based on:** [pipecat-nova-sonic-starter](https://github.com/camila-hinojosa-anez/pipecat-nova-sonic-starter) by Camila Hinojosa

```
Frontend → Daily.co Room → Pipecat Bot (containerized)
                              ↓
                          Pipecat Pipeline:
                          1. STT (Deepgram) - audio → text
                          2. AgentCore Runtime - text → response
                          3. TTS (Cartesia) - response → audio
                              ↓
                          Daily.co → Frontend
```

**Key Features:**
- ✅ **Cloud-agnostic**: Pipecat is opensource, works anywhere
- ✅ **Modular providers**: Swap STT/TTS without changing code
- ✅ **Daily.co transport**: WebRTC audio with built-in VAD
- ✅ **Low latency**: Streaming TTS with Cartesia
- ✅ **Better turn-taking**: Purpose-built for voice conversations

**Supported Providers (mix and match):**
- **STT**: Deepgram, AssemblyAI, AWS Transcribe, Azure, Google
- **TTS**: Cartesia, ElevenLabs, PlayHT, Deepgram Aura, Azure
- **Compute**: ECS, Kubernetes, Fly.io, Railway, Docker (any platform)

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

## Quick Start

### Voice Agent with Nova Sonic

```bash
cd voice-agent-with-nova-sonic
# See README.md for deployment instructions
```

### Voice Agent with Pipecat

```bash
cd voice-agent-with-pipecat
# See README.md for deployment instructions
```

---

## When to Use Each

### Use Nova Sonic if you want:
- ✅ Fastest deployment (serverless, no containers)
- ✅ Lower operational complexity
- ✅ AWS-native solution without external dependencies
- ✅ Pay-per-use pricing model
- ✅ Adequate turn-taking for most use cases

### Use Pipecat if you want:
- ✅ Better turn-taking and interruption handling
- ✅ Lower latency with streaming TTS
- ✅ Modular audio pipeline (swap STT/TTS providers)
- ✅ WebRTC support for browser integration
- ✅ Production-grade conversation quality

---

## Cost Comparison

**Shared Infrastructure (both versions use the same):**
- **AgentCore Runtime**: [Pay per request](https://aws.amazon.com/bedrock/pricing/) - ~$20/month (1,000 users × 10 sessions × 10 min)
- **AgentCore Memory**: [Included](https://aws.amazon.com/bedrock/pricing/) with AgentCore Runtime
- **Knowledge Base**: [S3 Vectors pricing](https://aws.amazon.com/bedrock/pricing/) - ~$8/month
- **Cognito**: [Free tier](https://aws.amazon.com/cognito/pricing/) < 50K MAUs - $0

**Variable Costs (per 1,000 users, 10 sessions each, 10 min/session):**

| Component | Nova Sonic Version | Pipecat Version |
|-----------|-------------------|-----------------|
| **Audio Framework** | [Nova Sonic](https://aws.amazon.com/bedrock/pricing/) (AWS paid) | [Pipecat](https://github.com/pipecat-ai/pipecat) (free, opensource) |
| **S2S/STT** | Nova Sonic S2S: ~$40 | [Deepgram](https://deepgram.com/pricing) Nova-2: ~$18 |
| **TTS** | Included in Nova Sonic | [Cartesia](https://cartesia.ai/pricing) Sonic: ~$20 |
| **WebRTC** | N/A | [Daily.co](https://www.daily.co/pricing) (free tier 10K min/month) |
| **Compute** | [Lambda](https://aws.amazon.com/lambda/pricing/): ~$10 | [ECS Fargate](https://aws.amazon.com/fargate/pricing/): ~$20 |
| **Other** | DynamoDB: < $2 | DynamoDB: < $2 |
| **Subtotal** | **~$52/month** | **~$60/month** |
| **Total (with shared)** | **~$80/month** | **~$88/month** |

**Key Differences:**
- **Nova Sonic**: All-in-one S2S service (STT + TTS bundled), simpler deployment
- **Pipecat**: Free framework, modular pipeline (swap STT/TTS providers), better turn-taking

*Note: Actual costs vary based on usage patterns, provider selection, and AWS region. Pricing links above for reference.*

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
