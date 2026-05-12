# Next Steps for Stack 03 (Lambda + WebSocket)

## Current Status

✅ **Phase 1 Complete:** Knowledge Base with S3 (Stack 01)  
✅ **Phase 2 Complete:** AgentCore Runtime + Memory (Stack 02)  
🚧 **Phase 3 In Progress:** Lambda S2S Handler + WebSocket API (Stack 03)

---

## Phase 3a: Local Testing (CURRENT)

### Goal
Test Nova Sonic locally to understand bidirectional streaming before building Lambda.

### Steps

1. **Navigate to test directory:**
   ```bash
   cd test-nova-sonic-local
   ```

2. **Set up environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure AWS credentials:**
   ```bash
   export AWS_ACCESS_KEY_ID="your-key"
   export AWS_SECRET_ACCESS_KEY="your-secret"
   export AWS_DEFAULT_REGION="us-east-1"
   ```

4. **Run simple test (no barge-in):**
   ```bash
   python nova_sonic_simple.py
   ```

5. **Run full test (with barge-in):**
   ```bash
   python nova_sonic.py --debug
   ```

### Expected Learnings

- ✅ How Nova Sonic event structure works
- ✅ Audio input/output flow
- ✅ Transcripts and `textOutput` events
- ✅ Barge-in behavior
- ✅ When to trigger AgentCore invocation

**⚠️ Critical:** Use **headset** for testing (PyAudio echo issue).

---

## Phase 3b: Lambda S2S Handler (NEXT)

### Goal
Build Lambda function that manages Nova Sonic bidirectional streaming and invokes AgentCore.

### Architecture

```
WebSocket API → Lambda → Nova Sonic ↔ Lambda → AgentCore Runtime
                   ↓
              DynamoDB
```

### Files to Create

```
lambdas/s2s_handler/
├── index.py                      # Lambda handler entry point
├── s2s_session_manager.py        # Nova Sonic streaming manager
├── s2s_events.py                 # Nova Sonic event constructors
├── agentcore_client.py           # AgentCore invocation
├── story_loader.py               # Load story from S3 metadata
├── requirements.txt              # Dependencies
└── Dockerfile (optional)         # For container deployment
```

### Key Implementation Details

1. **Lambda Handler (`index.py`):**
   - Handle WebSocket routes: `$connect`, `$disconnect`, `$default`
   - Extract `actor_id` from Cognito JWT token
   - Initialize `S2sSessionManager`
   - Route audio chunks to Nova Sonic
   - Forward responses to WebSocket client

2. **S2S Session Manager (`s2s_session_manager.py`):**
   - Based on workshop example: `/practice-speaking-with-sonic/speech-to-speech/workshops/python-server/s2s_session_manager.py`
   - Initialize bidirectional stream with Nova Sonic
   - Send audio input events
   - Listen for audio output and `textOutput` events
   - Trigger AgentCore on `textOutput`

3. **AgentCore Client (`agentcore_client.py`):**
   ```python
   import boto3
   
   def invoke_agentcore(runtime_arn: str, actor_id: str, session_id: str, prompt: str, story_context: dict = None):
       client = boto3.client('bedrock-agentcore', region_name='us-east-1')
       
       payload = {
           "prompt": prompt,
           "actor_id": actor_id,
       }
       
       if story_context:
           payload["story_context"] = story_context
       
       response = client.invoke_agent_runtime(
           agentRuntimeArn=runtime_arn,
           runtimeSessionId=session_id,
           contentType="application/json",
           payload=json.dumps(payload)
       )
       
       body = response['response'].read().decode('utf-8')
       return json.loads(body)['result']
   ```

4. **Story Loader (`story_loader.py`):**
   ```python
   import boto3
   import json
   
   def load_story_from_s3(bucket: str, story_title: str):
       s3 = boto3.client('s3')
       
       # Load metadata.json
       obj = s3.get_object(Bucket=bucket, Key='metadata.json')
       metadata = json.loads(obj['Body'].read())
       
       # Find story by title
       story = next((s for s in metadata['stories'] if s['title'] == story_title), None)
       
       if story and 'file' in story:
           # Load story content
           content_obj = s3.get_object(Bucket=bucket, Key=story['file'])
           story['content'] = content_obj['Body'].read().decode('utf-8')
       
       return story
   ```

### Dependencies (`requirements.txt`)

```
boto3>=1.35.0
aws_sdk_bedrock_runtime>=0.0.1
smithy-aws-core>=0.0.1
pytz
```

### Environment Variables (Set by CDK)

```python
AGENTCORE_RUNTIME_ARN = os.environ['AGENTCORE_RUNTIME_ARN']
STORIES_BUCKET_NAME = os.environ['STORIES_BUCKET_NAME']
CONNECTIONS_TABLE_NAME = os.environ['CONNECTIONS_TABLE_NAME']
AWS_REGION = os.environ['AWS_REGION']
```

---

## Phase 3c: API Gateway WebSocket (NEXT)

### Goal
Create WebSocket API with Cognito authorizer for client connections.

### CDK Construct

```python
# api_gateway/websocket_api.py
from aws_cdk import (
    aws_apigatewayv2 as apigwv2,
    aws_apigatewayv2_integrations as integrations,
    aws_cognito as cognito,
)

class WebSocketApi(Construct):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        s2s_handler: lambda_.Function,
        user_pool: cognito.UserPool,
        **kwargs,
    ):
        super().__init__(scope, construct_id, **kwargs)
        
        # WebSocket API
        self.api = apigwv2.WebSocketApi(
            self,
            "Api",
            api_name="PracticeSpeakingWebSocket",
            description="WebSocket API for Nova Sonic audio streaming",
        )
        
        # Cognito Authorizer
        authorizer = apigwv2.CfnAuthorizer(
            self,
            "CognitoAuthorizer",
            api_id=self.api.api_id,
            authorizer_type="REQUEST",
            identity_source=["route.request.querystring.token"],
            name="CognitoAuthorizer",
            authorizer_uri=f"arn:aws:apigateway:{Stack.of(self).region}:lambda:path/2015-03-31/functions/{authorizer_function.function_arn}/invocations",
        )
        
        # Routes
        self.api.add_route(
            "$connect",
            integration=integrations.WebSocketLambdaIntegration(
                "ConnectIntegration",
                s2s_handler,
            ),
            authorizer=authorizer,
        )
        
        self.api.add_route(
            "$disconnect",
            integration=integrations.WebSocketLambdaIntegration(
                "DisconnectIntegration",
                s2s_handler,
            ),
        )
        
        self.api.add_route(
            "$default",
            integration=integrations.WebSocketLambdaIntegration(
                "DefaultIntegration",
                s2s_handler,
            ),
        )
        
        # Stage
        stage = apigwv2.WebSocketStage(
            self,
            "Stage",
            web_socket_api=self.api,
            stage_name="prod",
            auto_deploy=True,
        )
        
        self.url = stage.url
```

### Cognito User Pool

```python
# cognito/user_pool.py
from aws_cdk import aws_cognito as cognito

class CognitoUserPool(Construct):
    def __init__(self, scope: Construct, construct_id: str, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        
        self.user_pool = cognito.UserPool(
            self,
            "UserPool",
            user_pool_name="PracticeSpeakingStudents",
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(email=True),
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
            standard_attributes=cognito.StandardAttributes(
                email=cognito.StandardAttribute(required=True, mutable=False),
                given_name=cognito.StandardAttribute(required=True, mutable=True),
            ),
            password_policy=cognito.PasswordPolicy(
                min_length=8,
                require_lowercase=True,
                require_uppercase=True,
                require_digits=True,
            ),
            removal_policy=RemovalPolicy.DESTROY,
        )
        
        self.user_pool_client = self.user_pool.add_client(
            "AppClient",
            user_pool_client_name="PracticeSpeakingWebApp",
            auth_flows=cognito.AuthFlow(
                user_password=True,
                user_srp=True,
            ),
        )
```

---

## Phase 4: Frontend (FUTURE)

### Goal
React frontend with audio recording, WebSocket streaming, and UI for practice sessions.

### Key Features

- Microphone access and recording
- WebSocket connection to API Gateway
- Real-time audio playback
- Transcript display
- Story selection from catalog
- Cognito authentication

---

## Testing Plan

### Phase 3a (Local)
- ✅ Test Nova Sonic locally with `nova_sonic.py`
- ✅ Verify audio input/output works
- ✅ Understand event structure

### Phase 3b (Lambda)
- ⬜ Test Lambda handler with mock WebSocket events
- ⬜ Verify AgentCore invocation works
- ⬜ Test story loading from S3

### Phase 3c (WebSocket API)
- ⬜ Test WebSocket connection with `wscat`
- ⬜ Test Cognito authorizer
- ⬜ Test audio streaming end-to-end

### Phase 4 (Frontend)
- ⬜ Test frontend locally with WebSocket server
- ⬜ Test deployed frontend with CloudFront
- ⬜ End-to-end integration test

---

## Questions to Answer

1. **Lambda timeout:** How long should Lambda run? Nova Sonic sessions can be 5-10 minutes.
   - **Answer:** Set Lambda timeout to 5 minutes (max for WebSocket connections).

2. **Connection management:** How to handle WebSocket disconnections?
   - **Answer:** DynamoDB TTL for auto-cleanup. Lambda cleanup on `$disconnect`.

3. **Story loading:** When to load story content?
   - **Answer:** On first message from frontend (include `story_title` in payload).

4. **AgentCore invocation:** When to invoke AgentCore?
   - **Answer:** On Nova Sonic `textOutput` event (user finished speaking).

5. **Memory persistence:** How to pass `actor_id` consistently?
   - **Answer:** Extract from Cognito JWT token on `$connect`, store in DynamoDB.

---

## Reference Implementations

### Nova Sonic Workshop (Python Server)
- Path: `/practice-speaking-with-sonic/speech-to-speech/workshops/python-server/`
- Key files:
  - `s2s_session_manager.py` - Bidirectional streaming
  - `s2s_events.py` - Event constructors
  - `server.py` - WebSocket server

### Nova Sonic Console Sample
- Path: `/practice-speaking-with-sonic/speech-to-speech/sample-codes/console-python/`
- Key files:
  - `nova_sonic_simple.py` - Basic example
  - `nova_sonic.py` - Full example with barge-in

### AgentCore Integration Sample
- Repo: `amazon-bedrock-agentcore-samples/03-integrations/nova/nova-sonic/`
- Shows multi-agent architecture with Nova Sonic

---

## Commands to Run

```bash
# Phase 3a: Local testing
cd test-nova-sonic-local
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python nova_sonic.py --debug

# Phase 3b: Build Lambda package
cd lambdas/s2s_handler
pip install -r requirements.txt -t .
zip -r s2s_handler.zip .

# Phase 3c: Deploy Stack 03
cd 03-lambda-websocket-stack
cdk deploy
```
