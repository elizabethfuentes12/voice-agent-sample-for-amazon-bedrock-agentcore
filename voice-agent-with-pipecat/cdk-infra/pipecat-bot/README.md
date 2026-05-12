# Pipecat Bot - FREE Version

Voice agent bot using Pipecat with FREE Whisper STT and Coqui TTS.

## Quick Start (Local Testing)

### 1. Install dependencies

```bash
cd voice-agent-with-pipecat/cdk-infra/pipecat-bot

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install Pipecat + FREE providers
pip install -r requirements.txt
```

### 2. Get Daily.co credentials

1. Create free account at [daily.co](https://www.daily.co/) (10K min/month FREE)
2. Get API key from dashboard
3. Create a room or use the API to create one

### 3. Set environment variables

```bash
# AWS (for AgentCore)
export AWS_REGION=us-east-1
export AGENTCORE_RUNTIME_ARN=$(aws ssm get-parameter --name /practice-speaking-v2/agentcore/runtime-arn --query 'Parameter.Value' --output text)

# Daily.co room
export DAILY_ROOM_URL="https://your-domain.daily.co/your-room"
export DAILY_TOKEN="your-room-token"  # Optional, for private rooms

# User identification
export ACTOR_ID="test-user-001"
export SESSION_ID="test-session-001"
```

### 4. Run the bot

```bash
python bot.py
```

The bot will:
1. Connect to the Daily.co room
2. Use Whisper (FREE) for speech-to-text
3. Call AgentCore for agent responses
4. Use Coqui TTS (FREE) for text-to-speech
5. Stream audio back to Daily.co

## Deploying to Production

Pipecat is cloud-agnostic and can run anywhere Docker runs:

### Option 1: AWS ECS Fargate (~$20/month)
```bash
cd ../
cdk deploy PracticeSpeaking-Pipecat-dev
```

### Option 2: Fly.io (cheaper for low traffic)
```bash
fly launch
fly deploy
```

### Option 3: Railway (simple deployment)
```bash
railway init
railway up
```

### Option 4: Self-hosted (FREE compute)
```bash
docker build -t pipecat-bot .
docker run -e AWS_REGION=us-east-1 \
  -e AGENTCORE_RUNTIME_ARN=... \
  -e DAILY_ROOM_URL=... \
  pipecat-bot
```

## Upgrade to Paid Providers

Want lower latency? Edit `bot.py`:

```python
# Replace Whisper with Deepgram (faster)
from pipecat.services.deepgram import DeepgramSTTService
stt = DeepgramSTTService(
    api_key=os.getenv("DEEPGRAM_API_KEY"),
    language="en-US",
)

# Replace Coqui with Cartesia (lower latency)
from pipecat.services.cartesia import CartesiaTTSService
tts = CartesiaTTSService(
    api_key=os.getenv("CARTESIA_API_KEY"),
    voice_id="a0e99841-438c-4a64-b679-ae501e7d6091",
)
```

Update requirements.txt:
```
pipecat-ai[daily,cartesia,deepgram]
```

## Cost Comparison

| Component | FREE Version | Paid Version |
|-----------|-------------|--------------|
| STT | Whisper ($0) | Deepgram (~$18/mo) |
| TTS | Coqui ($0) | Cartesia (~$20/mo) |
| WebRTC | Daily.co ($0 < 10K min) | Daily.co ($0 < 10K min) |
| Compute | Your choice | Your choice |
| **Total STT/TTS** | **$0** | **~$38/mo** |

+ AgentCore (~$20/mo) + Knowledge Base (~$8/mo) + Compute (varies)

## Troubleshooting

### "ModuleNotFoundError: No module named 'TTS'"

```bash
pip install TTS>=0.22.0
```

### "Could not load Whisper model"

Whisper will download model on first run (~140MB for base.en). Wait for download to complete.

### "Daily.co connection failed"

Check that `DAILY_ROOM_URL` is correct and the room exists:
```bash
curl -H "Authorization: Bearer $DAILY_API_KEY" https://api.daily.co/v1/rooms
```

### Audio quality issues

Try a larger Whisper model in `bot.py`:
```python
stt = WhisperSTTService(model="small.en")  # or "medium.en"
```

Larger models are more accurate but slower.
