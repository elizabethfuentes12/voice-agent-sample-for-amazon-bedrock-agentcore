# Testing Practice Speaking - Pipecat Version

## Status

✅ **AgentCore Working** - English tutor agent responds correctly  
🚧 **Pipecat Integration** - In progress (requires portaudio system dependency)  
✅ **Daily.co Room Created** - https://elifue.daily.co/k7O7HjUkBUWItcNi6EVE

## Test AgentCore (Working)

```bash
cd voice-agent-with-pipecat/cdk-infra/pipecat-bot

# Create virtualenv
python3 -m venv .venv
source .venv/bin/activate

# Install boto3
pip install boto3

# Test AgentCore
export AGENTCORE_RUNTIME_ARN=$(aws ssm get-parameter --name /practice-speaking-v2/agentcore/runtime-arn --query 'Parameter.Value' --output text)
export AWS_REGION="us-east-1"
export ACTOR_ID="test-user-maria"
export SESSION_ID="test-session"

python bot_minimal.py
```

**Expected Output:**
```
=== Pipecat Bot - AgentCore Test ===
Runtime ARN: arn:aws:bedrock-agentcore:us-east-1:...
Actor ID: test-user-maria
Session ID: test-session-00000000000000000000000

[1] User: Hello, my name is John and I want to practice English.
[1] Agent: Hello John! It's so wonderful to meet you! 🌟 ...

[2] User: Can you help me with pronunciation?
[2] Agent: Absolutely, John! I'd be happy to help you with pronunciation! ...

[3] User: How do you say 'dangerous'?
[3] Agent: Great question, John! The word "dangerous" is pronounced...

✅ Test complete!
```

## Full Pipecat Bot (Requires System Dependencies)

The full Pipecat bot with Whisper STT + Coqui TTS requires system dependencies:

```bash
# macOS
brew install portaudio ffmpeg

# Ubuntu/Debian
apt-get install portaudio19-dev ffmpeg libsndfile1

# Then install Python dependencies
pip install -r requirements.txt
```

## Test Results (2026-05-11)

| Component | Status | Notes |
|-----------|--------|-------|
| AgentCore Runtime | ✅ Working | Returns proper English tutor responses |
| AgentCore Memory | ✅ Working | Persists across sessions |
| Knowledge Base | ✅ Deployed | KB ID: 30EAQWDTTE |
| Daily.co Room | ✅ Created | Room URL available |
| Pipecat Integration | 🚧 Pending | Needs portaudio system dependency |
| Whisper STT | ⏸️ Pending | Requires portaudio |
| Coqui TTS | ⏸️ Pending | Requires portaudio |

## Next Steps

1. Install system dependencies (portaudio, ffmpeg)
2. Complete Pipecat pipeline integration
3. Test full audio pipeline: Daily.co → Whisper → AgentCore → Coqui → Daily.co
4. Deploy to ECS Fargate for production

## Sample AgentCore Response

**User**: "Hello, my name is Maria"

**Agent**: "Hello Maria! It's so wonderful to meet you! 🌟 I'm your English teacher, and I'm here to help you practice your spoken English through reading and discussing stories together. I can already tell your English is quite good from how you introduced yourself! Since this is our first time meeting, I'd love to know - have you practiced English conversation before, or would this be your first time doing story-based practice with me? We can start with a story today if you'd like! I have many different types - adventure stories, stories about travel, friendship, mystery, or everyday life situations. What kind of story sounds interesting to you, Maria? Don't worry about making mistakes - that's how we learn! I'm here to help you speak more clearly and naturally, and I'll always be encouraging and patient with you. 😊 What would you like to try today?"

✅ **Agent personality and teaching approach working perfectly!**
