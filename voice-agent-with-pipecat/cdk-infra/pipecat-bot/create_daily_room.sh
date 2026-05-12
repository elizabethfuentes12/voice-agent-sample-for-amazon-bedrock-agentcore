#!/bin/bash
set -e

echo "=== Creating Daily.co Room ==="
echo ""

if [ -z "$DAILY_API_KEY" ]; then
    echo "❌ ERROR: DAILY_API_KEY not set"
    echo ""
    echo "To get your API key:"
    echo "1. Go to https://dashboard.daily.co/"
    echo "2. Sign in (or create free account)"
    echo "3. Go to Developers > API Keys"
    echo "4. Copy your API key"
    echo ""
    echo "Then run:"
    echo "  export DAILY_API_KEY='your-api-key'"
    echo "  ./create_daily_room.sh"
    exit 1
fi

# Create room via API
echo "Creating room with Daily.co API..."
RESPONSE=$(curl -s -X POST https://api.daily.co/v1/rooms \
    -H "Authorization: Bearer $DAILY_API_KEY" \
    -H "Content-Type: application/json" \
    -d '{
        "properties": {
            "enable_chat": true,
            "enable_screenshare": false,
            "start_video_off": true,
            "start_audio_off": false,
            "exp": null
        }
    }')

# Extract room URL
ROOM_URL=$(echo $RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['url'])" 2>/dev/null || echo "")

if [ -z "$ROOM_URL" ]; then
    echo "❌ ERROR: Failed to create room"
    echo "Response: $RESPONSE"
    exit 1
fi

echo "✅ Room created successfully!"
echo ""
echo "Room URL: $ROOM_URL"
echo ""
echo "To test the bot, run:"
echo ""
echo "  export DAILY_ROOM_URL='$ROOM_URL'"
echo "  export ACTOR_ID='test-user-001'"
echo "  export SESSION_ID='test-session-001'"
echo "  ./test_local.sh"
echo ""
echo "Then open this URL in your browser: $ROOM_URL"
