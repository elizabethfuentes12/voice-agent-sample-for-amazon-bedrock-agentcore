#!/usr/bin/env python3
"""
AgentCore Stack - CDK App
Deploy this SECOND, after Knowledge Base stack is deployed.
Reads KB ID from SSM Parameter Store.
"""
import os
import sys
import aws_cdk as cdk

# Add parent directory to path to import shared constructs
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stacks.agentcore_stack import AgentCoreStack

app = cdk.App()

# Get environment configuration
account = os.getenv("CDK_DEFAULT_ACCOUNT")
region = os.getenv("CDK_DEFAULT_REGION", "us-east-1")
stage = os.getenv("STAGE", "dev")

# Create AgentCore stack
AgentCoreStack(
    app,
    f"PracticeSpeaking-AgentCore-{stage}",
    env=cdk.Environment(account=account, region=region),
    description=f"Practice Speaking - AgentCore Memory and Runtime ({stage})",
)

app.synth()
