# Stack 03 - Lambda Response Streaming + Cognito

Lambda with Response Streaming + Cognito for secure Nova Sonic bidirectional audio streaming with AgentCore Runtime integration.

![AWS CDK](https://img.shields.io/badge/AWS%20CDK-2.253.1-orange) ![Python](https://img.shields.io/badge/Python-3.12-blue) ![Lambda](https://img.shields.io/badge/AWS-Lambda-ED7100) ![Cognito](https://img.shields.io/badge/Amazon-Cognito-C7131F)

---

## Architecture

![Architecture](./imgs/architecture.png)

## What This Stack Does

Deploys secure serverless streaming infrastructure for Nova Sonic:

- **Lambda Function URL** with Response Streaming (15 min timeout)
- **IAM Authentication** - requires AWS Signature V4 (no public access)
- **Cognito User Pool** - email + strong password authentication
- **Cognito Identity Pool** - temporary AWS credentials for frontend
- **DynamoDB Sessions Table** - tracks active WebSocket connections
- **Automatic AgentCore integration** - reads Runtime ARN from SSM (Stack 02)
- **CORS restrictions** - only specified domains allowed

Perfect for production-ready voice conversation applications with enterprise security.

---

## Security Features

```
┌─────────────────────────────────────────────────────────────┐
│               03-lambda-websocket-stack (CDK)               │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐                                           │
│  │  Cognito     │                                           │
│  │  User Pool   │                                           │
│  │  • Students  │                                           │
│  └──────────────┘                                           │
│         │                                                    │
│         ▼                                                    │
│  ┌──────────────────────────────────────────────┐          │
│  │  API Gateway WebSocket API                   │          │
│  │  • $connect (with Cognito authorizer)       │          │
│  │  • $disconnect                                │          │
│  │  • $default (audio streaming)                │          │
│  └──────────────────────────────────────────────┘          │
│         │                                                    │
│         ▼                                                    │
│  ┌──────────────────────────────────────────────┐          │
│  │  Lambda S2S Handler                          │          │
│  │  • S2sSessionManager (Nova Sonic streaming)  │          │
│  │  • AgentCore invocation on textOutput        │          │
│  │  • Story context from S3 metadata            │          │
│  └──────────────────────────────────────────────┘          │
│         │                    │                               │
│         ▼                    ▼                               │
│  ┌──────────────┐   ┌────────────────────────┐            │
│  │  DynamoDB    │   │  Nova Sonic Model      │            │
│  │  Connections │   │  (amazon.nova-sonic-v1:0) │         │
│  │  Table       │   └────────────────────────┘            │
│  └──────────────┘            │                              │
│                               ▼                              │
│                      ┌────────────────────────┐            │
│                      │  AgentCore Runtime     │            │
│                      │  (from Stack 02)       │            │
│                      │  via SSM: runtime-arn  │            │
│                      └────────────────────────┘            │
│                                                              │
│  SSM Parameters:                                            │
│  • /practice-speaking/websocket/api-url                    │
│  • /practice-speaking/cognito/user-pool-id                 │
│  • /practice-speaking/agentcore/runtime-arn (read-only)   │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Prerequisites

- AWS account with Bedrock, Lambda, API Gateway access
- **Stack 02 (AgentCore) deployed first**
- AWS CDK CLI: `npm install -g aws-cdk`
- Python 3.12+
- AWS credentials configured

---

## Quick Start

### Deploy

```bash
# 1. Verify Stack 02 is deployed
aws ssm get-parameter --name /practice-speaking/agentcore/runtime-arn

# 2. Navigate to stack directory
cd 03-lambda-websocket-stack

# 3. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Deploy stack
cdk deploy --require-approval never
```

**Expected duration**: ~3-5 minutes

**What gets deployed:**
- ✅ **Cognito User Pool** - Student authentication
- ✅ **API Gateway WebSocket API** - Real-time audio streaming endpoint
- ✅ **Lambda S2S Handler** - Nova Sonic bidirectional streaming manager
- ✅ **DynamoDB Connections Table** - Active WebSocket connections
- ✅ **IAM Roles** - Permissions for Lambda, API Gateway, DynamoDB, Bedrock, AgentCore
- ✅ **SSM Parameters** - WebSocket URL, Cognito Pool ID for frontend access

---

## Testing Locally

Before deploying, you can test Nova Sonic locally using the console Python sample:

```bash
# Navigate to the local test directory
cd ../test-nova-sonic-local

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set AWS credentials
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_DEFAULT_REGION="us-east-1"

# Run the simple example (no barge-in, great for understanding event structure)
python nova_sonic_simple.py

# Or run the full bidirectional example (with barge-in support)
python nova_sonic.py

# Or run with debug mode
python nova_sonic.py --debug
```

**Expected behavior:**
- Microphone captures your audio
- Audio streams to Nova Sonic
- Nova Sonic responds with audio playback
- Console shows transcripts ("User: ..." and "Assistant: ...")
- Press Enter to end conversation

**⚠️ Important:** Use a **headset** for testing. PyAudio has echo issues with open speakers that can cause unexpected interruptions.

---

## How It Works

### Session Flow

1. **Frontend connects to WebSocket API**
   - User logs in with Cognito
   - Frontend gets `actor_id` (Cognito sub) and JWT token
   - Frontend calls WebSocket `$connect` route with Cognito authorizer

2. **Lambda S2S Handler initializes**
   - Creates `S2sSessionManager` for Nova Sonic bidirectional streaming
   - Reads `story_context` from S3 metadata (if provided by frontend)
   - Starts listening for audio chunks from frontend

3. **Audio streaming begins**
   - Frontend sends audio chunks via WebSocket
   - Lambda forwards to Nova Sonic via `InvokeModelWithBidirectionalStream`
   - Nova Sonic returns audio + `textOutput` events

4. **AgentCore integration**
   - On Nova Sonic `textOutput` event, Lambda invokes AgentCore Runtime
   - Passes `actor_id`, `session_id`, `story_context`, user message
   - AgentCore responds with teaching feedback/corrections
   - Lambda sends response back to Nova Sonic for audio generation

5. **Frontend receives responses**
   - Audio chunks streamed back via WebSocket
   - Transcripts displayed in UI
   - User can interrupt (barge-in) at any time

### Lambda Function Structure

```
lambdas/s2s_handler/
├── index.py                    # Lambda handler (WebSocket event routing)
├── s2s_session_manager.py      # Nova Sonic bidirectional streaming
├── s2s_events.py               # Nova Sonic event constructors
├── agentcore_client.py         # AgentCore Runtime invocation
├── story_loader.py             # Load story metadata from S3
└── requirements.txt            # Dependencies
```

### Nova Sonic Event Types

**Input Events (Frontend → Lambda → Nova Sonic):**
- `audioInput` - Raw audio chunks (PCM 16kHz mono)
- `promptStart` - Initialize conversation with system prompt and tool use config
- `promptEnd` - Signal end of input

**Output Events (Nova Sonic → Lambda → Frontend):**
- `audioOutput` - Audio response chunks (PCM 24kHz mono)
- `textOutput` - Transcripts of user speech and assistant responses
- `toolUse` - Tool invocation requests (triggers AgentCore)
- `conversationEnd` - Session complete

---

## Environment Variables

The Lambda S2S Handler uses these environment variables (set automatically by CDK):

| Variable | Description | Source |
|----------|-------------|--------|
| `AGENTCORE_RUNTIME_ARN` | AgentCore Runtime to invoke | SSM from Stack 02 |
| `STORIES_BUCKET_NAME` | S3 bucket with story metadata | SSM from Stack 01 |
| `CONNECTIONS_TABLE_NAME` | DynamoDB connections table | CDK output |
| `AWS_REGION` | AWS region | Lambda default |

---

## Testing the WebSocket API

### Option 1: Test with WebSocket Client

```bash
# Install wscat
npm install -g wscat

# Get WebSocket URL
WS_URL=$(aws ssm get-parameter \
  --name /practice-speaking/websocket/api-url \
  --query 'Parameter.Value' \
  --output text)

# Connect (replace TOKEN with Cognito JWT)
wscat -c "$WS_URL?token=YOUR_COGNITO_JWT"

# Send test message (audio encoded as base64)
> {"action":"audio","data":"BASE64_ENCODED_AUDIO_CHUNK"}
```

### Option 2: Test with Python Script

```python
import asyncio
import websockets
import json
import boto3

# Get WebSocket URL from SSM
ssm = boto3.client('ssm', region_name='us-east-1')
ws_url = ssm.get_parameter(Name='/practice-speaking/websocket/api-url')['Parameter']['Value']

async def test_websocket():
    async with websockets.connect(f"{ws_url}?token=YOUR_COGNITO_JWT") as ws:
        # Send audio chunk
        await ws.send(json.dumps({
            "action": "audio",
            "data": "BASE64_ENCODED_AUDIO"
        }))
        
        # Receive response
        response = await ws.recv()
        print(response)

asyncio.run(test_websocket())
```

---

## Troubleshooting

| Issue | Cause | Resolution |
|-------|-------|------------|
| **WebSocket connection denied** | Invalid Cognito token or authorizer misconfigured | Verify JWT token is valid and not expired. Check authorizer logs in CloudWatch |
| **Lambda timeout on audio streaming** | Large audio chunks or slow AgentCore response | Increase Lambda timeout to 5 minutes. Check AgentCore logs |
| **No audio output from Nova Sonic** | Audio format mismatch or encoding error | Verify PCM 16kHz mono input. Check base64 encoding |
| **Echo/interruptions in audio** | PyAudio issue with open speakers | **Use headset** for testing, not open speakers |
| **AgentCore not invoked** | Runtime ARN not found in SSM | Verify Stack 02 is deployed and SSM parameter exists |
| **Story context not loaded** | S3 bucket or metadata missing | Verify stories uploaded to S3 with metadata.json |
| **DynamoDB connection not saved** | IAM permissions missing | Verify Lambda has `dynamodb:PutItem` permission |

---

## Cost Breakdown

| Service | Monthly Cost (Estimated) | Notes |
|---------|--------------------------|-------|
| **Lambda S2S Handler** | $5-10/month | Pay-per-invocation (1M requests = $0.20) |
| **API Gateway WebSocket** | $1-5/month | First 1M messages $1 |
| **DynamoDB Connections** | < $1/month | On-demand, low traffic |
| **Cognito User Pool** | Free | First 50K MAUs free |
| **Nova Sonic** | Variable | Pay-per-audio-minute (~$0.01/min) |
| **Total** | **~$7-16/month** | Depends on usage |

---

## Development Phases

| Phase | Status | Description |
|-------|--------|-------------|
| **Phase 3a** | ✅ Local testing | Test Nova Sonic locally with console Python |
| **Phase 3b** | 🚧 Lambda S2S Handler | Bidirectional streaming manager |
| **Phase 3c** | 🚧 API Gateway WebSocket | Real-time connection endpoint |
| **Phase 3d** | 🚧 Cognito Integration | Student authentication |

---

## References

- [Amazon Nova Sonic](https://aws.amazon.com/ai/generative-ai/nova/speech/)
- [Nova Sonic API Reference](https://docs.aws.amazon.com/nova/latest/userguide/input-events.html)
- [API Gateway WebSocket APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-websocket-api.html)
- [Cognito User Pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-identity-pools.html)
- [Nova Sonic Samples](https://github.com/aws-samples/amazon-nova-samples/tree/main/speech-to-speech)

---

## Contributing

Contributions are welcome! See [CONTRIBUTING](../../CONTRIBUTING.md) for more information.

---

## Security

If you discover a potential security issue in this project, notify AWS/Amazon Security via the [vulnerability reporting page](http://aws.amazon.com/security/vulnerability-reporting/). Please do **not** create a public GitHub issue.

---

## License

This library is licensed under the MIT-0 License. See the [LICENSE](../../LICENSE) file for details.

---

## Security Best Practices

### CORS Configuration

**⚠️ Current Configuration (Development Only):**
```python
allowed_origins=["*"]  # Allows ANY website to call your API
```

**✅ Production Configuration:**

When deploying Stack 04 (Frontend), restrict CORS to your CloudFront domain:

```python
# In app.py
lambda_stack = LambdaStreamingStack(
    app,
    "PracticeSpeaking-LambdaWebSocket-prod",
    allowed_origins=[
        "https://your-cloudfront-domain.cloudfront.net",
        "https://your-custom-domain.com",  # Optional custom domain
    ],
)
```

### Why This Matters

| Risk | Impact |
|------|--------|
| **Cost Abuse** | Anyone can consume your Bedrock/Lambda credits |
| **CSRF Attacks** | Malicious sites can make requests on behalf of users |
| **Data Theft** | Attackers can embed your endpoint in phishing sites |

**Rule of thumb:** `allowed_origins=["*"]` is acceptable ONLY for:
- Local development
- Public demos where cost doesn't matter
- POCs with no sensitive data

For production apps, **always restrict to your frontend domain**.

