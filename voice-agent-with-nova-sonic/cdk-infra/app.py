#!/usr/bin/env python3
"""
CDK App entry point for Practice Speaking with Nova Sonic.
Deploys infrastructure for AgentCore Runtime, Memory, Gateway, and frontend.
"""
import os
import aws_cdk as cdk
from practice_speaking_stack import PracticeSpeakingStack

app = cdk.App()

# Get environment configuration
account = os.getenv("CDK_DEFAULT_ACCOUNT", os.getenv("AWS_ACCOUNT"))
region = os.getenv("CDK_DEFAULT_REGION", os.getenv("AWS_REGION", "us-east-1"))
stage = os.getenv("STAGE", "dev")

# Create main stack (Nova Sonic version)
PracticeSpeakingStack(
    app,
    f"PracticeSpeaking-NovaSonic-{stage}",
    env=cdk.Environment(account=account, region=region),
    description=f"Practice Speaking with Nova Sonic - Lambda Streaming ({stage})",
)

app.synth()
