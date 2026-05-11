#!/usr/bin/env python3
"""
Stack 03: Lambda S2S Handler with Response Streaming + Cognito.

Uses Lambda Function URL with IAM authentication and InvokeMode.RESPONSE_STREAM
for secure real-time bidirectional audio streaming with Nova Sonic.

Security: Cognito User Pool + Identity Pool + IAM auth on Function URL.
"""
import os
import sys

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import aws_cdk as cdk
from stacks.lambda_websocket_stack import LambdaStreamingStack

app = cdk.App()

# Get allowed origins from environment variable or context
# Example: export ALLOWED_ORIGINS="https://yourdomain.com,https://www.yourdomain.com"
allowed_origins_str = os.environ.get("ALLOWED_ORIGINS", "")
if allowed_origins_str:
    allowed_origins = [origin.strip() for origin in allowed_origins_str.split(",")]
else:
    # For local development only - use specific domain in production
    allowed_origins = ["http://localhost:3000"]
    print("⚠️  ALLOWED_ORIGINS not set - defaulting to localhost:3000 for development")
    print("   Set ALLOWED_ORIGINS env var with your frontend domain(s) for production")

LambdaStreamingStack(
    app,
    "PracticeSpeaking-LambdaStreaming-dev",
    allowed_origins=allowed_origins,
    env=cdk.Environment(
        account=os.environ.get("CDK_DEFAULT_ACCOUNT"),
        region=os.environ.get("CDK_DEFAULT_REGION", "us-east-1"),
    ),
    description="Lambda with IAM auth + Response Streaming for Practice Speaking",
)

app.synth()
