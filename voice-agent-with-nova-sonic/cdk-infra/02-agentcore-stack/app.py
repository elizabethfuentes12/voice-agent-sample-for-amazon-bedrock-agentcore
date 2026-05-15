#!/usr/bin/env python3
"""
AgentCore Stack - CDK App
Deploy this SECOND, after Knowledge Base stack is deployed.
Reads KB ID from SSM Parameter Store.
"""
import os
import aws_cdk as cdk

from agentcore_stack import AgentCoreStack

app = cdk.App()

# Get environment configuration
account = os.getenv("CDK_DEFAULT_ACCOUNT")
region = os.getenv("CDK_DEFAULT_REGION", "us-east-1")
stage = os.getenv("STAGE", "dev")

# Create AgentCore stack
AgentCoreStack(
    app,
    f"PracticeSpeakingV3-AgentCore-{stage}",
    env=cdk.Environment(account=account, region=region),
    description=f"Practice Speaking V3 - AgentCore Memory and Runtime ({stage})",
)

app.synth()
