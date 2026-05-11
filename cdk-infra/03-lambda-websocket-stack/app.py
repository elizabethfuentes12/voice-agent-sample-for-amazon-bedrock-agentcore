#!/usr/bin/env python3
"""
Stack 03: Lambda S2S Handler with Response Streaming.

Uses Lambda Function URL with InvokeMode.RESPONSE_STREAM for real-time
bidirectional audio streaming with Nova Sonic.
"""
import os
import sys

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import aws_cdk as cdk
from stacks.lambda_websocket_stack import LambdaStreamingStack

app = cdk.App()

LambdaStreamingStack(
    app,
    "PracticeSpeaking-LambdaStreaming-dev",
    env=cdk.Environment(
        account=os.environ.get("CDK_DEFAULT_ACCOUNT"),
        region=os.environ.get("CDK_DEFAULT_REGION", "us-east-1"),
    ),
    description="Lambda with Response Streaming for Practice Speaking with Nova Sonic",
)

app.synth()
