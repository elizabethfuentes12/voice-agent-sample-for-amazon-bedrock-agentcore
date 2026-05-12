# Pipecat Bot - Quick Start Guide

## ✅ What Works

- **AgentCore Integration** - English tutor agent with Memory and Knowledge Base
- **Daily.co Room** - WebRTC transport ready
- **Whisper STT** - FREE speech-to-text (self-hosted)
- **Coqui TTS** - FREE text-to-speech (opensource)

## 🚀 Quick Test (5 minutes)

### Step 1: Install System Dependencies

```bash
# macOS
brew install portaudio ffmpeg

# Ubuntu/Debian  
sudo apt-get install portaudio19-dev ffmpeg libsndfile1
```

### Step 2: Install Python Dependencies

```bash
cd voice-agent-with-pipecat/cdk-infra/pipecat-bot

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install all dependencies
pip install -r requirements.txt
```

### Step 3: Test AgentCore (Simple)

```bash
# Set environment variables
export AGENTCORE_RUNTIME_ARN=$(aws ssm get-parameter --name /practice-speaking-v2/agentcore/runtime-arn --query 'Parameter.Value' --output text)
export AWS_REGION="us-east-1"
export ACTOR_ID="maria-test"
export SESSION_ID="session-001"

# Run simple test
python bot_minimal.py
```

**Expected output:**
```
=== Pipecat Bot - AgentCore Test ===
Runtime ARN: arn:aws:bedrock-agentcore:...
Actor ID: maria-test
Session ID: session-001-00000000000000000000

[1] User: Hello, my name is John and I want to practice English.
[1] Agent: Hello John! It's so wonderful to meet you! 🌟 I'm your English teacher...

✅ Test complete!
```

### Step 4: Test Full Bot (Advanced)

**Requirements:**
- Daily.co API key (get free at https://dashboard.daily.co/)
- Daily.co room URL (created with API or dashboard)

```bash
# Set all environment variables
export DAILY_ROOM_URL="https://your-domain.daily.co/your-room"
export DAILY_TOKEN=""  # Optional for public rooms
export AGENTCORE_RUNTIME_ARN=$(aws ssm get-parameter --name /practice-speaking-v2/agentcore/runtime-arn --query 'Parameter.Value' --output text)
export AWS_REGION="us-east-1"
export ACTOR_ID="test-user-001"
export SESSION_ID="test-session-001"

# Run full bot
python bot_working.py
```

**First run will be slow** (~2-3 minutes) because it downloads:
- Whisper model (~140MB)
- Coqui TTS model (~80MB)

Once models are cached, startup is fast (~10 seconds).

## 📁 Files

| File | Purpose |
|------|---------|
| `bot_minimal.py` | ✅ Test AgentCore only (text-based, no audio) |
| `bot_working.py` | 🚧 Full pipeline (Whisper + AgentCore + Coqui + Daily.co) |
| `requirements.txt` | All Python dependencies |
| `Dockerfile` | For production deployment |

## 🎯 What Each Script Does

### bot_minimal.py
- Tests AgentCore integration
- No audio required
- Quick validation (~5 seconds)
- **Use this to verify AgentCore works**

### bot_working.py
- Full audio pipeline
- Requires Daily.co room
- Downloads models on first run
- **Use this for complete end-to-end test**

## 🐛 Troubleshooting

### "ModuleNotFoundError: No module named 'portaudio'"

```bash
brew install portaudio  # macOS
pip install pyaudio
```

### "Whisper model not found"

Models download automatically on first run. Wait 2-3 minutes.

### "Daily.co connection failed"

Check that:
1. `DAILY_ROOM_URL` is correct
2. Room exists and is active
3. Token is valid (if using private room)

### "AgentCore error: Parameter validation failed"

Check that `AGENTCORE_RUNTIME_ARN` is correct:
```bash
aws ssm get-parameter --name /practice-speaking-v2/agentcore/runtime-arn --query 'Parameter.Value' --output text
```

## 🎉 Success Criteria

✅ **bot_minimal.py works** = AgentCore is ready  
✅ **bot_working.py loads models** = Full pipeline ready  
✅ **Can join Daily.co room** = Ready for voice testing

## 📝 Next Steps

1. Test `bot_minimal.py` first (AgentCore only)
2. If that works, test `bot_working.py` (full pipeline)
3. Deploy to production with CDK (see main README.md)

## 🔗 Links

- Daily.co Dashboard: https://dashboard.daily.co/
- Whisper Model Info: https://github.com/openai/whisper
- Coqui TTS Docs: https://github.com/coqui-ai/TTS
- AgentCore Docs: https://docs.aws.amazon.com/bedrock-agentcore/
