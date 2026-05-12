#!/bin/bash
set -e

echo "=== Pipecat Bot - Local Testing ==="
echo ""

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

echo "Activating virtual environment..."
source .venv/bin/activate

echo "Installing dependencies..."
pip install -q -r requirements.txt

echo ""
echo "=== Configuration Check ==="
echo ""

# Check AgentCore ARN
if [ -z "$AGENTCORE_RUNTIME_ARN" ]; then
    echo "Getting AgentCore Runtime ARN from SSM..."
    export AGENTCORE_RUNTIME_ARN=$(aws ssm get-parameter \
        --name /practice-speaking-v2/agentcore/runtime-arn \
        --query 'Parameter.Value' \
        --output text 2>/dev/null || echo "")

    if [ -z "$AGENTCORE_RUNTIME_ARN" ]; then
        echo "❌ ERROR: Could not get AgentCore Runtime ARN"
        echo "Run: export AGENTCORE_RUNTIME_ARN=<your-arn>"
        exit 1
    fi
fi
echo "✅ AgentCore Runtime: ${AGENTCORE_RUNTIME_ARN:0:50}..."

# Check AWS Region
if [ -z "$AWS_REGION" ]; then
    export AWS_REGION="us-east-1"
fi
echo "✅ AWS Region: $AWS_REGION"

# Check Daily.co credentials
if [ -z "$DAILY_ROOM_URL" ]; then
    echo ""
    echo "❌ DAILY_ROOM_URL not set"
    echo ""
    echo "To get Daily.co credentials (FREE):"
    echo "1. Go to https://dashboard.daily.co/signup"
    echo "2. Create free account"
    echo "3. Create a room in the dashboard"
    echo "4. Copy the room URL"
    echo ""
    echo "Then run:"
    echo "  export DAILY_ROOM_URL='https://your-domain.daily.co/your-room'"
    echo "  export DAILY_TOKEN='your-room-token'  # Optional for public rooms"
    echo "  export ACTOR_ID='test-user-001'"
    echo "  export SESSION_ID='test-session-001'"
    echo ""
    echo "Or create room via API:"
    echo "  export DAILY_API_KEY='your-api-key'"
    echo "  ./create_daily_room.sh"
    exit 1
fi
echo "✅ Daily.co Room: $DAILY_ROOM_URL"

# Set defaults for actor and session
if [ -z "$ACTOR_ID" ]; then
    export ACTOR_ID="test-user-$(date +%s)"
fi
if [ -z "$SESSION_ID" ]; then
    export SESSION_ID="test-session-$(date +%s)"
fi
echo "✅ Actor ID: $ACTOR_ID"
echo "✅ Session ID: $SESSION_ID"

echo ""
echo "=== Starting Pipecat Bot ==="
echo ""
echo "The bot will:"
echo "  1. Connect to Daily.co room: $DAILY_ROOM_URL"
echo "  2. Use Whisper (FREE) for speech recognition"
echo "  3. Call AgentCore for English tutor responses"
echo "  4. Use Coqui TTS (FREE) for voice synthesis"
echo ""
echo "To test:"
echo "  1. Open this URL in your browser: $DAILY_ROOM_URL"
echo "  2. Allow microphone access"
echo "  3. Start speaking in English"
echo "  4. The bot will respond with corrections and feedback"
echo ""
echo "Press Ctrl+C to stop the bot"
echo ""

python bot.py
