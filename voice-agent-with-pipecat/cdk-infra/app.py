#!/usr/bin/env python3
"""
CDK App entry point for Practice Speaking with Pipecat.
Deploys infrastructure for AgentCore Runtime, Memory, and Pipecat bot on ECS.
"""
import os
import aws_cdk as cdk

from stacks.kb_stack import KnowledgeBaseStack
from stacks.agentcore_stack import AgentCoreStack
from stacks.pipecat_ecs_stack import PipecatEcsStack

app = cdk.App()

# Get environment configuration
account = os.getenv("CDK_DEFAULT_ACCOUNT", os.getenv("AWS_ACCOUNT"))
region = os.getenv("CDK_DEFAULT_REGION", os.getenv("AWS_REGION", "us-east-1"))
stage = os.getenv("STAGE", "dev")

env = cdk.Environment(account=account, region=region)

# Stack 01: Knowledge Base
kb_stack = KnowledgeBaseStack(
    app,
    f"PracticeSpeaking-KB-{stage}",
    env=env,
    description="Practice Speaking - Knowledge Base with story catalog",
)

# Stack 02: AgentCore Runtime + Memory
agentcore_stack = AgentCoreStack(
    app,
    f"PracticeSpeaking-AgentCore-{stage}",
    kb_id=kb_stack.kb_id,
    env=env,
    description="Practice Speaking - AgentCore Runtime with Memory",
)
agentcore_stack.add_dependency(kb_stack)

# Stack 03: Pipecat on ECS Fargate
allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")

pipecat_stack = PipecatEcsStack(
    app,
    f"PracticeSpeaking-Pipecat-{stage}",
    allowed_origins=allowed_origins,
    env=env,
    description="Practice Speaking - Pipecat bot on ECS Fargate (FREE version)",
)
pipecat_stack.add_dependency(agentcore_stack)

app.synth()
