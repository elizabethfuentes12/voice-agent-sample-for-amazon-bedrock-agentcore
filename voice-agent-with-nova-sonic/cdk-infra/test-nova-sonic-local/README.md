# Test Nova Sonic Locally

Test Amazon Nova Sonic bidirectional audio streaming locally before deploying Lambda.

---

## Prerequisites

- Python 3.12+
- AWS credentials configured
- **Headset** (required - PyAudio has echo issues with open speakers)
- Working microphone

---

## Installation

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set AWS credentials
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_DEFAULT_REGION="us-east-1"
```

**macOS users:** If PyAudio fails to install:
```bash
brew install portaudio
pip install pyaudio
```

**Ubuntu/Debian users:**
```bash
sudo apt-get install portaudio19-dev
pip install pyaudio
```

---

## Usage

### Simple Example (No Barge-In)

Great for understanding Nova Sonic event structure:

```bash
python nova_sonic_simple.py
```

- Speaks to microphone
- Nova Sonic responds with audio
- Console shows transcripts
- Press Enter to end

### Full Example (With Barge-In)

True bidirectional communication with interruptions:

```bash
python nova_sonic.py

# Or with debug logging
python nova_sonic.py --debug
```

- Speak to microphone
- **Can interrupt** while Nova Sonic is speaking (barge-in)
- More natural conversation flow
- Press Enter to end

---

## Expected Behavior

1. **Connection:** Script connects to Bedrock Nova Sonic
2. **Greeting:** Nova Sonic says hello
3. **Your turn:** Speak into microphone
4. **Transcript:** Console shows "User: [your speech]"
5. **Response:** Nova Sonic responds with audio
6. **Transcript:** Console shows "Assistant: [response]"
7. **Loop:** Continue conversation
8. **End:** Press Enter to disconnect

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Echo/interruptions | **Use headset**, not open speakers |
| No microphone input | Check default input device in system settings |
| PyAudio installation error | Install `portaudio` first (see above) |
| AWS credentials error | Run `aws configure` or set env vars |
| No audio output | Check speakers not muted, output device selected |

---

## What to Test

Before deploying Lambda, verify:

- ✅ Audio input captured correctly
- ✅ Nova Sonic responds with audio
- ✅ Transcripts appear in console
- ✅ Barge-in works (in `nova_sonic.py`)
- ✅ Connection stable for 2-3 minute conversation
- ✅ No echo issues with headset

---

## Next Steps

Once local testing works:

1. Deploy Stack 03 (Lambda + WebSocket)
2. Test with frontend (Stack 04)
3. Integrate with AgentCore Runtime (Stack 02)
