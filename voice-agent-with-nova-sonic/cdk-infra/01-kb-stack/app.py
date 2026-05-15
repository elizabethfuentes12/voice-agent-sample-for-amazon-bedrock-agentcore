#!/usr/bin/env python3
"""
Knowledge Base Stack - CDK App
Deploy this FIRST to create KB and save KB ID to SSM.
"""
import os
import aws_cdk as cdk

from kb_stack import KnowledgeBaseStack

app = cdk.App()

# Get environment configuration
account = os.getenv("CDK_DEFAULT_ACCOUNT")
region = os.getenv("CDK_DEFAULT_REGION", "us-east-1")
stage = os.getenv("STAGE", "dev")

# Create Knowledge Base stack
KnowledgeBaseStack(
    app,
    f"PracticeSpeakingV3-KB-{stage}",
    env=cdk.Environment(account=account, region=region),
    description=f"Practice Speaking V3 - Knowledge Base with S3 Vectors ({stage})",
)

app.synth()
