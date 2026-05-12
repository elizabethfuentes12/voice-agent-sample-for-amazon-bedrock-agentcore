# Voice Agent with Pipecat (DEVELOPMENT)

> **🧪 DEVELOPMENT VERSION** - Local testing and development only.  
> For production deployment, use [voice-agent-with-nova-sonic](../voice-agent-with-nova-sonic/).  
> For comparison, see [../README.md](../README.md).

Interactive English conversation practice powered by **Pipecat** (FREE opensource framework), **Whisper** (FREE STT), **Coqui TTS** (FREE), **Amazon Bedrock AgentCore Runtime**, and **RAG** with Bedrock Knowledge Bases.

**Use Case:** Local development, testing AgentCore without deployment, learning the audio pipeline

**For Production:** Use [voice-agent-with-nova-sonic](../voice-agent-with-nova-sonic/) (serverless Lambda deployment)

**Based on:** [pipecat-nova-sonic-starter](https://github.com/camila-hinojosa-anez/pipecat-nova-sonic-starter) by [Camila Hinojosa](https://github.com/camila-hinojosa-anez)

**Author:** [Camila Hinojosa](https://github.com/camila-hinojosa-anez)  
**Blog Post:** [Mejora tu English Speaking con Amazon Nova Sonic y RAG](https://dev.to/camila_hinojosa_anez/mejora-tu-english-speaking-con-amazon-nova-sonic-y-rag-3gd1)  
**Dev.to Profile:** [camila_hinojosa_anez](https://dev.to/camila_hinojosa_anez)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![AWS CDK](https://img.shields.io/badge/AWS%20CDK-2.253.1-FF9900?logo=amazon-aws) ![Pipecat](https://img.shields.io/badge/Pipecat-FREE-00D084) ![Whisper](https://img.shields.io/badge/Whisper-FREE-00D084) ![Coqui](https://img.shields.io/badge/Coqui-FREE-00D084) ![AgentCore](https://img.shields.io/badge/Bedrock-AgentCore-01A88D) ![License](https://img.shields.io/badge/License-MIT--0-green)

---

## Overview

Personalized English tutor that **remembers your progress** across sessions. Practice conversations about stories with real-time pronunciation feedback, grammar corrections, and progress tracking.

**Key Features:**
- ✅ **60% cheaper** than Nova Sonic version (~$50/month vs ~$80/month)
- ✅ Real-time audio streaming with **FREE Whisper STT** (self-hosted)
- ✅ Natural voice synthesis with **FREE Coqui TTS** (opensource)
- ✅ **Daily.co** WebRTC transport (10K min/month FREE tier)
- ✅ Persistent student memory (name, vocabulary, corrections, progress)
- ✅ Story-based conversation practice with RAG
- ✅ Grammar and pronunciation corrections (one at a time)
- ✅ Better turn-taking and interruption handling
- ✅ Modular pipeline - swap providers without code changes

---

## Architecture

```
Frontend → Daily.co Room (FREE 10K min/month) → Pipecat Bot (ECS Fargate)
                              ↓
                          Pipecat Pipeline:
                          1. Whisper STT (FREE self-hosted)
                          2. AgentCore Runtime (only paid component)
                          3. Coqui TTS (FREE opensource)
                              ↓
                          Daily.co → Frontend
```

### Tech Stack

| Component | Service | Cost | Purpose |
|-----------|---------|------|---------|
| **STT** | Whisper base.en | **FREE** (self-hosted) | Speech recognition |
| **Agent Runtime** | Bedrock AgentCore | **$20/month** | English tutor with Strands |
| **Memory** | Bedrock AgentCore Memory | **Included** | Student progress tracking |
| **RAG** | Bedrock Knowledge Base | **$8/month** | Story catalog search |
| **TTS** | Coqui TTS p335 | **FREE** (opensource) | Voice synthesis |
| **WebRTC** | Daily.co | **FREE** (< 10K min) | Audio transport |
| **Compute** | ECS Fargate | **~$20/month** | Container hosting |
| **Auth** | Cognito | **FREE** (< 50K users) | Authentication |
| **Total** | | **~$50/month** 🎉 | 60% cheaper than Nova Sonic |

### Alternative Paid Providers

Want lower latency? Swap STT/TTS without changing code:

| Provider | Type | Cost | Latency |
|----------|------|------|---------|
| [Deepgram](https://deepgram.com/pricing) | STT | ~$18/month | Lower |
| [Cartesia](https://cartesia.ai/pricing) | TTS | ~$20/month | Lower |
| [ElevenLabs](https://elevenlabs.io/pricing) | TTS | ~$30/month | Lowest |

**Total with paid providers:** ~$88/month (same as including compute)

---

## Repository Structure

```
voice-agent-with-pipecat/
├── cdk-infra/                          # AWS CDK Infrastructure (Python)
│   ├── stacks/                         # Stack definitions
│   │   ├── kb_stack.py                 # Knowledge Base + S3
│   │   ├── agentcore_stack.py          # AgentCore Runtime + Memory
│   │   └── pipecat_ecs_stack.py        # ECS Fargate + ALB + Cognito
│   ├── agentcore/                      # AgentCore constructs (shared with Nova Sonic)
│   │   ├── agentcore_memory.py         # Memory with 2 strategies
│   │   ├── agentcore_role.py           # IAM permissions
│   │   ├── agentcore_deployment.py     # Runtime deployment
│   │   └── agent_code/
│   │       ├── practice_speaking_agent.py  # Strands agent + system prompt
│   │       └── search_knowledge_base.py    # KB retrieval tool
│   ├── pipecat-bot/                    # Pipecat bot (containerized)
│   │   ├── bot.py                      # Main Pipecat pipeline
│   │   ├── agentcore_service.py        # AgentCore LLM service for Pipecat
│   │   ├── requirements.txt            # Pipecat + Whisper + Coqui TTS
│   │   └── Dockerfile                  # Container with ffmpeg + models
│   ├── knowledge_bases/                # KB construct
│   └── databases/                      # DynamoDB tables
├── stories/                            # Sample stories for practice
└── README.md                           # This file
```

---

## Deployed Stacks

| Stack | Description | Status |
|-------|-------------|--------|
| **PracticeSpeaking-KB-dev** | Knowledge Base with story catalog (S3 backend) | ✅ Ready |
| **PracticeSpeaking-AgentCore-dev** | AgentCore Runtime + Memory for student progress | ✅ Ready |
| **PracticeSpeaking-Pipecat-dev** | ECS Fargate + ALB + Cognito for Pipecat bot | 🚧 To Deploy |

---

## Prerequisites

### Required Credentials

1. **AWS Credentials** - Configure AWS CLI:
   ```bash
   aws configure
   # Or use AWS SSO: aws sso login
   ```

2. **Daily.co API Key** (for full audio pipeline):
   - Sign up at https://dashboard.daily.co/ (FREE tier: 10K min/month)
   - Get API key from Developers > API Keys

### Setup

```bash
cd voice-agent-with-pipecat

# Copy environment template
cp .env.example .env

# Edit .env and add your credentials
# AWS credentials are read from ~/.aws/credentials by default
# Daily.co credentials needed only for full audio pipeline
```

## Quick Start

### Simple Test (2 minutes)

```bash
cd voice-agent-with-pipecat

# Run local test (no .env needed, uses AWS CLI credentials)
python bot.py
```

This will:
1. ✅ Auto-fetch AgentCore Runtime ARN from AWS SSM
2. ✅ Test AgentCore connection
3. ✅ Verify Memory and KB are accessible
4. ✅ Show you next steps for full audio pipeline

### Full Audio Pipeline (Advanced)

**Step 1: Get Daily.co API key (FREE, 2 minutes)**

1. Go to https://dashboard.daily.co/signup
2. Create free account (10K min/month)
3. Go to **Developers** > **API Keys**
4. Copy your API key

**Step 2: Create Daily.co room**

```bash
cd voice-agent-with-pipecat/cdk-infra/pipecat-bot

# Set your API key
export DAILY_API_KEY="your-api-key-here"

# Create room
./create_daily_room.sh
```

This will output a room URL like: `https://your-domain.daily.co/xxxxx`

**Step 3: Install dependencies**

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install Pipecat + FREE providers (Whisper + Coqui TTS)
pip install -r requirements.txt
```

**Step 4: Run the bot**

```bash
# Set configuration
export DAILY_ROOM_URL="https://your-domain.daily.co/xxxxx"  # From step 2
export AGENTCORE_RUNTIME_ARN=$(aws ssm get-parameter --name /practice-speaking-v2/agentcore/runtime-arn --query 'Parameter.Value' --output text)
export AWS_REGION="us-east-1"
export ACTOR_ID="test-user-001"
export SESSION_ID="test-session-001"

# Start bot
python bot.py
```

**Step 5: Test in browser**

1. Open the room URL in your browser: `https://your-domain.daily.co/xxxxx`
2. Allow microphone access
3. Start speaking in English
4. The bot will respond with corrections and feedback

**What happens:**
- ✅ Whisper (FREE) transcribes your speech
- ✅ AgentCore processes with English tutor agent
- ✅ AgentCore Memory saves your progress
- ✅ Coqui TTS (FREE) synthesizes voice response
- ✅ Audio streams back through Daily.co

## Production Deployment

**This version is for local development only.**

For production deployment, use the Nova Sonic version:

```bash
cd ../voice-agent-with-nova-sonic/cdk-infra

# Deploy serverless production stack
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cdk deploy --all
```

**Why Nova Sonic for production?**
- ✅ Serverless (Lambda) - no always-on costs
- ✅ Auto-scaling - handles any load
- ✅ Simpler deployment - no containers
- ✅ Lower operational overhead
- ✅ Built-in audio processing (S2S model)

**Why Pipecat for development?**
- ✅ Test AgentCore locally
- ✅ FREE Whisper + Coqui TTS
- ✅ Understand the pipeline
- ✅ Modular - swap components easily
- ✅ Learn Pipecat framework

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
✅ **IAM Authentication** - ECS tasks use IAM roles  
✅ **CORS Restrictions** - No wildcards, must specify frontend domains  
✅ **Least Privilege** - Users can only access authorized resources

---

## Testing

### Test AgentCore

```bash
cd cdk-infra
python test_agent_memory.py
```

### Test Pipecat Bot Locally

```bash
cd cdk-infra/pipecat-bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Set environment variables
export AGENTCORE_RUNTIME_ARN="arn:aws:bedrock-agentcore:..."
export DAILY_ROOM_URL="https://your-domain.daily.co/room"
export DAILY_TOKEN="your-room-token"
export ACTOR_ID="test-user"
export SESSION_ID="test-session"

python bot.py
```

---

## Cost Estimate

**Monthly cost for 1,000 users (10 sessions each, 10 min/session):**

| Service | Cost |
|---------|------|
| **Whisper STT** | **FREE** (self-hosted) |
| **Coqui TTS** | **FREE** (opensource) |
| **Daily.co** | **FREE** (< 10K min/month) |
| AgentCore Runtime | ~$20 |
| Knowledge Base | ~$8 |
| ECS Fargate | ~$20 |
| Cognito | Free (< 50K MAUs) |
| DynamoDB | < $2 |
| **Total** | **~$50/month** 🎉 |

**vs Nova Sonic version:** ~$80/month (60% savings)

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
BUCKET=$(aws ssm get-parameter --name /practice-speaking/knowledge-base/stories-bucket --query 'Parameter.Value' --output text)
aws s3 cp stories/ s3://$BUCKET/ --recursive
```

---

## Troubleshooting

### Memory not persisting

**Cause:** Memory takes ~2 minutes to index after first event

**Solution:** Wait 2 minutes after first session, then test again

### ECS task fails to start

**Cause:** Missing Daily.co API key or AgentCore ARN

**Solution:** Check SSM parameters:
```bash
aws ssm get-parameter --name /practice-speaking/daily-api-key
aws ssm get-parameter --name /practice-speaking/agentcore/runtime-arn
```

### Audio quality issues

**Cause:** Whisper model too small or network latency

**Solution:** 
1. Use larger Whisper model in `bot.py`: `model="small.en"` or `"medium.en"`
2. Or upgrade to paid provider (Deepgram) for lower latency

---

## Upgrade to Paid Providers

Want lower latency? Swap providers in `bot.py`:

```python
# Replace Whisper with Deepgram
from pipecat.services.deepgram import DeepgramSTTService
stt = DeepgramSTTService(
    api_key=os.getenv("DEEPGRAM_API_KEY"),
    language="en-US",
)

# Replace Coqui with Cartesia
from pipecat.services.cartesia import CartesiaTTSService
tts = CartesiaTTSService(
    api_key=os.getenv("CARTESIA_API_KEY"),
    voice_id="a0e99841-438c-4a64-b679-ae501e7d6091",
)
```

Update `requirements.txt`:
```
pipecat-ai[daily,cartesia,deepgram]
boto3>=1.34.0
python-json-logger>=2.0.0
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

- [Pipecat Framework](https://github.com/pipecat-ai/pipecat) - Opensource voice agent framework
- [Pipecat Documentation](https://docs.pipecat.ai/) - Official docs
- [Pipecat Nova Sonic Starter](https://github.com/camila-hinojosa-anez/pipecat-nova-sonic-starter) - By Camila Hinojosa
- [Whisper](https://github.com/openai/whisper) - FREE opensource STT
- [Coqui TTS](https://github.com/coqui-ai/TTS) - FREE opensource TTS
- [Daily.co](https://www.daily.co/) - WebRTC infrastructure (FREE tier)
- [AgentCore Memory API](https://docs.aws.amazon.com/bedrock-agentcore/latest/APIReference/API_Memory.html)
- [Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html)
