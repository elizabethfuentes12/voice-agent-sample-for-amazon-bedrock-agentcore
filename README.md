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
| [voice-agent-with-nova-sonic](./voice-agent-with-nova-sonic/) | Voice agent using **Amazon Nova Sonic** for bidirectional speech-to-speech streaming | ![Nova Sonic](https://img.shields.io/badge/Amazon-Nova%20Sonic-01A88D) ![Lambda](https://img.shields.io/badge/AWS-Lambda-ED7100) ![Cognito](https://img.shields.io/badge/Amazon-Cognito-C7131F) | ✅ Production Ready |
| [voice-agent-with-pipecat](./voice-agent-with-pipecat/) | Voice agent using **Pipecat** framework for modular audio pipeline with better turn-taking | ![Pipecat](https://img.shields.io/badge/Pipecat-Framework-4A90E2) ![ECS](https://img.shields.io/badge/Amazon-ECS-ED7100) | 🚧 In Development |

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

```
Frontend → WebSocket → ECS Fargate (Pipecat Bot)
                          ↓
                       Pipecat Pipeline:
                       1. STT (Transcribe/Deepgram) - audio → text
                       2. AgentCore Runtime - text → response
                       3. TTS (ElevenLabs/Cartesia) - response → audio
                          ↓
                       Frontend (audio playback)
```

**Key Features:**
- ✅ Modular audio pipeline (STT, LLM, TTS separated)
- ✅ Better turn-taking and interruption handling
- ✅ Lower latency with streaming TTS
- ✅ Support for multiple TTS providers (ElevenLabs, Cartesia, Deepgram)
- ✅ WebRTC support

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

**Monthly cost for 1,000 users (10 sessions each, 10 min sessions):**

| Component | Nova Sonic Version | Pipecat Version |
|-----------|-------------------|-----------------|
| **Framework** | Nova Sonic (AWS paid) | Pipecat (free, opensource) |
| S2S Model | Nova Sonic: ~$40 | N/A (modular pipeline) |
| STT | Included in Nova | Transcribe: ~$12 |
| TTS | Included in Nova | ElevenLabs: ~$30 |
| Compute | Lambda: ~$10 | ECS Fargate: ~$20 |
| AgentCore | ~$20 | ~$20 |
| Knowledge Base | ~$8 | ~$8 |
| Other (Cognito, DynamoDB) | < $2 | < $2 |
| **Total** | **~$80/month** | **~$92/month** |

**Key Difference:**
- **Nova Sonic**: All-in-one S2S service (simpler but less flexible)
- **Pipecat**: Free framework, pay only for STT/TTS providers you choose

*Note: Costs vary based on actual usage patterns and provider selection*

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
- [Pipecat Framework](https://github.com/pipecat-ai/pipecat)
- [Pipecat Documentation](https://docs.pipecat.ai/)
- [ECS Fargate](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html)

### Common
- [AgentCore Memory API](https://docs.aws.amazon.com/bedrock-agentcore/latest/APIReference/API_Memory.html)
- [Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html)
- [Cognito Identity Pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-identity.html)
