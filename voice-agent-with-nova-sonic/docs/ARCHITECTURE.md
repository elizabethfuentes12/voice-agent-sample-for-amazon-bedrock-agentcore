# Practice Speaking - Architecture Documentation

## Overview

English conversation practice application using Amazon Nova Sonic (S2S), Bedrock AgentCore, Cognito, and Knowledge Base.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND (React)                        │
│                                                                 │
│  1. User logs in with Cognito                                   │
│  2. Fetches stories catalog from S3                             │
│  3. User selects story → frontend fetches full content from S3  │
│  4. WebSocket connects → sends story + actor_id (Cognito sub)   │
│  5. Real-time audio streaming with Nova Sonic                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ WebSocket (actor_id + story_context)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    API GATEWAY WEBSOCKET                        │
│                                                                 │
│  Routes: $connect, $disconnect, $default                        │
│  Authorizer: Cognito User Pool                                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ Invoke
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  LAMBDA S2S HANDLER (Python)                    │
│                                                                 │
│  - Manages Nova Sonic bidirectional audio streaming             │
│  - Receives textOutput events from Nova Sonic                   │
│  - Extracts user speech text                                    │
│  - Invokes AgentCore Runtime with:                              │
│    * prompt: user speech text                                   │
│    * actor_id: Cognito sub (for memory isolation)               │
│    * story_context: story metadata + content (first message)    │
│    * session_id: UUID for this practice session                 │
│  - Returns agent response as audio via Nova Sonic               │
│  - Stores session state in DynamoDB                             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ InvokeRuntime
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│              BEDROCK AGENTCORE RUNTIME (Strands)                │
│                                                                 │
│  - BedrockAgentCoreApp with system prompt                       │
│  - Receives story context on first invocation                   │
│  - Reads story together with student                            │
│  - Corrects pronunciation/grammar (one at a time)               │
│  - Asks discussion questions                                    │
│  - Tracks progress in AgentCore Memory                          │
│  - Optional: search_knowledge_base for recommendations          │
└─────────────────────────────────────────────────────────────────┘
                              │
                 ┌────────────┼────────────┐
                 │            │            │
                 ▼            ▼            ▼
         ┌───────────┐ ┌──────────┐ ┌──────────┐
         │ Nova      │ │AgentCore │ │Knowledge │
         │ Sonic S2S │ │ Memory   │ │   Base   │
         └───────────┘ └────┬─────┘ └──────────┘
                            │
                       ┌────┴────┐
                       │Strategy │
                       │  IDs    │
                       └─────────┘
              LearningProgress + StudentPreferences
```

## Components

### 1. Authentication - Amazon Cognito

**User Pool**: `practice-speaking-students`
- Self-signup enabled
- Email as username
- Email verification required
- Custom attributes:
  - `english_level`: beginner | intermediate | advanced
  - `learning_goal`: TOEFL, Cambridge, conversation, etc.

**App Client**: `practice-speaking-web`
- Auth flows: USER_SRP_AUTH (Secure Remote Password)
- OAuth 2.0 Authorization Code Grant
- Token validity:
  - Access/ID tokens: 60 minutes
  - Refresh token: 30 days

**Identity Pool**: `practice-speaking-identity`
- Provides AWS credentials for WebSocket connections
- No unauthenticated access

**actor_id**: Cognito User ID (`sub` claim from ID token)
- Format: `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`
- Unique per user, persists across sessions
- Used for Memory isolation in AgentCore

### 2. Knowledge Base - Story Catalog

**S3 Bucket**: `practice-speaking-stories-{account}-{region}`
- Stores ~100 English learning stories as `.txt` files
- Public read access for catalog browsing
- Structure:
  ```
  stories/
  ├── 001_The-Gift-of-the-Magi.txt
  ├── 001_The-Gift-of-the-Magi.json  (metadata)
  ├── 002_Thank-You-Mam.txt
  ├── ...
  └── catalog.json  (all stories metadata)
  ```

**Catalog Schema** (`catalog.json`):
```json
{
  "version": "1.0",
  "total_stories": 100,
  "levels": ["beginner", "intermediate", "advanced"],
  "sources": ["American Literature", "Project Gutenberg"],
  "stories": [
    {
      "title": "The Gift of the Magi",
      "author": "O. Henry",
      "source": "American Literature",
      "url": "https://...",
      "filename": "001_The-Gift-of-the-Magi.txt",
      "s3_key": "stories/001_The-Gift-of-the-Magi.txt",
      "reading_time_minutes": 7,
      "word_count": 2156,
      "level": "intermediate"
    }
  ]
}
```

**Bedrock Knowledge Base**: `PracticeSpeakingStories`
- Vector storage: OpenSearch Serverless
- Embeddings: Titan Embeddings V2
- Index: `practice-speaking-index`
- **Usage**: OPTIONAL tool for story recommendations ("What should I read next?")
- **NOT used during practice** — story content passed from frontend

### 3. AgentCore Memory

**Memory ID**: Stored in SSM `/practice-speaking/agentcore/memory-id`

**Strategy 1: LearningProgress** (Semantic Memory)
- Stores: lessons completed, vocabulary, corrections, improvements
- TTL: 3 days
- Retrieval: top_k=20, relevance_score=0.3
- Example records:
  - "Completed 'The Gift of the Magi' on 2025-05-10. Rating: 4 stars."
  - "Learned vocabulary: sacrifice, precious, magi, wise men"
  - "Corrected pronunciation: 'dangerous' (DAIN-jer-uhs)"
  - "Improvement: 'th' sounds much clearer compared to previous session"

**Strategy 2: StudentPreferences** (User Preference Memory)
- Stores: name, goals, level, favorite topics
- TTL: 3 days
- Retrieval: top_k=10, relevance_score=0.3
- Example records:
  - "Student name: Maria"
  - "English level: intermediate"
  - "Learning goal: TOEFL exam preparation"
  - "Favorite genres: classic literature, fairy tales"

### 4. Lambda S2S Handler

**Function**: `practice-speaking-s2s-handler`
- Runtime: Python 3.12
- Timeout: 15 minutes (for long conversations)
- Memory: 512 MB
- Environment variables:
  - `AGENT_RUNTIME_ARN`: AgentCore Runtime ARN
  - `SESSION_TABLE`: DynamoDB sessions table
  - `REGION`: AWS region

**Event Flow**:
1. **$connect**: WebSocket connects → store connectionId in DynamoDB
2. **$default**: Receive message from frontend
   - **First message**: Contains `story_context` + `actor_id` (Cognito sub)
   - Start Nova Sonic S2S session
   - Listen for `textOutput` events (user speech transcription)
   - Invoke AgentCore Runtime with prompt + actor_id + story_context
   - Stream agent response back as audio
3. **$disconnect**: Clean up Nova Sonic session, delete DynamoDB record

**Payload to AgentCore**:
```json
{
  "prompt": "Hello, I want to practice English",
  "actor_id": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
  "story_context": {
    "title": "The Gift of the Magi",
    "author": "O. Henry",
    "content": "Full story text..."
  }
}
```

### 5. AgentCore Runtime

**Runtime**: `PracticeSpeakingAgent`
- Model: Claude Sonnet 4 (us.anthropic.claude-sonnet-4-20250514-v1:0)
- Framework: Strands Agent
- Session manager: AgentCoreMemorySessionManager

**System Prompt**: Kind, encouraging English teacher
- Reads story together with student
- Corrects pronunciation/grammar (one at a time)
- Asks discussion questions
- Tracks progress in memory
- Gives 5-star rating at session end

**Tools**:
- `search_knowledge_base`: OPTIONAL, only for story recommendations

**Environment Variables**:
- `BEDROCK_AGENTCORE_MEMORY_ID`: Memory ID
- `FACTS_STRATEGY_ID`: LearningProgress strategy ID
- `PREFERENCES_STRATEGY_ID`: StudentPreferences strategy ID
- `AWS_REGION`: us-east-1
- `MODEL_ID`: Claude Sonnet 4 model ID

### 6. DynamoDB Sessions Table

**Table**: `practice-speaking-sessions`
- Partition key: `connectionId` (WebSocket connection ID)
- Sort key: `sessionId` (practice session UUID)
- GSI: `SessionIdIndex` (query by sessionId)
- TTL: 24 hours (cleanup old sessions)
- Billing: PAY_PER_REQUEST
- Encryption: SSE enabled
- Point-in-time recovery: enabled

**Record Schema**:
```json
{
  "connectionId": "abc123xyz",
  "sessionId": "550e8400-e29b-41d4-a716-446655440000",
  "actorId": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
  "storyTitle": "The Gift of the Magi",
  "startTime": "2025-05-10T19:30:00Z",
  "lastActivity": "2025-05-10T19:45:00Z",
  "status": "active",
  "ttl": 1715468700
}
```

## Session Flow (End-to-End)

### 1. User Login
```
Frontend → Cognito User Pool → ID Token (with sub claim)
```

### 2. Story Selection
```
Frontend → S3 → Fetch catalog.json
User selects story → Frontend → S3 → Fetch full story content
```

### 3. Start Practice Session
```
Frontend → API Gateway WebSocket → Lambda S2S Handler
Message: {
  action: "start",
  actorId: "{cognito-sub}",
  storyContext: {
    title: "...",
    author: "...",
    content: "..."
  }
}
```

### 4. Lambda Initializes Session
```
Lambda → DynamoDB: Store session record
Lambda → Nova Sonic: Start S2S session
Lambda → AgentCore: Invoke with story_context + actor_id
AgentCore → Memory: Retrieve user's learning progress
AgentCore → Response: "Welcome back, [Name]! Ready to read together?"
Lambda → Nova Sonic: Stream audio response
Nova Sonic → Frontend: Audio playback
```

### 5. Read Story Together
```
Student speaks → Nova Sonic → textOutput event → Lambda
Lambda → AgentCore: Invoke with prompt (user speech text)
AgentCore: "Great reading! Let's try 'dangerous' again. It's DAIN-jer-uhs."
AgentCore → Memory: Store correction
Lambda → Nova Sonic → Frontend: Audio feedback
```

### 6. Discussion
```
Student speaks → Nova Sonic → Lambda → AgentCore
AgentCore: "What did you think about Della's decision to sell her hair?"
Student speaks → Nova Sonic → Lambda → AgentCore
AgentCore: "Interesting answer! Just one note—we say 'she was' not 'she were.'"
AgentCore → Memory: Store correction
```

### 7. End Session
```
Student: "I'm done"
AgentCore: "Great job today! 4 stars. Your pronunciation improved!"
AgentCore → Memory: Store session summary + rating
Lambda → DynamoDB: Update session status to "completed"
```

## Deployment

### Prerequisites
- AWS Account with Bedrock access (us-east-1)
- AWS CLI configured
- Python 3.12+
- Node.js 18+ (for CDK)

### Step 1: Download Stories
```bash
cd scripts
uv pip install requests beautifulsoup4
uv run python download_stories.py  # Downloads ~100 stories
uv run python create_stories_catalog.py  # Creates catalog.json
```

### Step 2: Deploy Infrastructure
```bash
cd cdk-infra
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cdk bootstrap  # First time only
cdk deploy
```

### Step 3: Upload Stories to S3
```bash
cd scripts
./upload_stories.sh  # Uploads stories + catalog.json
./upload_catalog.sh  # Uploads catalog.json (public read)
```

### Step 4: Get Memory Strategy IDs
```bash
MEMORY_ID=$(aws ssm get-parameter --name /practice-speaking/agentcore/memory-id --query 'Parameter.Value' --output text)
aws bedrock-agent-runtime get-memory --memory-id $MEMORY_ID
# Note the strategy IDs for LearningProgress and StudentPreferences
```

### Step 5: Update AgentCore Runtime Environment Variables
- AWS Console → Bedrock → AgentCore → Runtimes → Edit
- Update `FACTS_STRATEGY_ID` and `PREFERENCES_STRATEGY_ID` with actual values

### Step 6: Deploy Frontend
```bash
cd react-client
npm install
# Update .env with Cognito User Pool ID, Client ID, WebSocket URL
npm start  # Dev server at http://localhost:3000
```

## Cost Estimate (Monthly)

- **Cognito**: Free tier (50,000 MAUs), then $0.0055/MAU
- **Lambda S2S Handler**: ~$15 (100 sessions/day × 5 min avg)
- **AgentCore Runtime**: ~$50 (Claude Sonnet 4 inference)
- **AgentCore Memory**: ~$5 (DynamoDB storage + retrieval)
- **Knowledge Base**: ~$25 (OpenSearch Serverless collection)
- **Nova Sonic**: Variable (depends on audio duration)
- **API Gateway WebSocket**: ~$10 (connection minutes)
- **S3 + CloudFront**: ~$5 (static hosting)
- **DynamoDB Sessions Table**: ~$2 (PAY_PER_REQUEST)

**Total**: ~$112-150/month (excluding Nova Sonic inference)

## Security Best Practices

1. **Authentication**: Cognito User Pool with SRP auth
2. **Authorization**: API Gateway authorizer validates JWT tokens
3. **Least Privilege IAM**: AgentCore role has minimal permissions
4. **Encryption**: All data encrypted at rest (S3, DynamoDB, Memory)
5. **HTTPS/WSS**: TLS in transit for all connections
6. **Session Isolation**: actor_id ensures memory isolation per user
7. **No Secrets in Code**: All credentials in AWS Secrets Manager or SSM
8. **CloudWatch Logging**: All Lambda/AgentCore logs for audit trail

## Monitoring & Observability

- **CloudWatch Logs**: Lambda S2S handler, AgentCore Runtime
- **CloudWatch Metrics**: Lambda invocations, AgentCore latency, WebSocket connections
- **X-Ray Tracing**: End-to-end request tracing
- **Memory Analytics**: Track memory retrieval success rate via logs
- **Session Analytics**: DynamoDB queries for usage patterns

## Future Enhancements

- [ ] Multi-language support (Spanish, French, etc.)
- [ ] Advanced feedback with IPA phonetic notation
- [ ] Progress dashboard (charts, stats, badges)
- [ ] Story difficulty recommendations based on past performance
- [ ] Group practice sessions (multiple students)
- [ ] Teacher dashboard (monitor student progress)
- [ ] Mobile app (iOS/Android)
- [ ] Offline mode with local TTS
