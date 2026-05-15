"""
AgentCore Memory Stack - Creates only Memory with semantic and preference strategies.
"""
from aws_cdk import Stack, CfnOutput
from constructs import Construct
from agentcore_constructs.agentcore_memory import AgentCoreMemory


class AgentCoreStack(Stack):
    """
    Stack 2: AgentCore Memory only.
    Creates Memory with two strategies:
    - SemanticMemoryStrategy: /facts/{actorId}/ namespace
    - UserPreferenceMemoryStrategy: /preferences/{actorId}/ namespace
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        stk = Stack.of(self)
        region = stk.region

        # Create Memory with namespaces
        memory = AgentCoreMemory(self, "Memory")

        # Outputs
        CfnOutput(
            self,
            "StackRegion",
            value=region,
            description="AWS Region for deployment"
        )

        CfnOutput(
            self,
            "MemoryId",
            value=memory.memory.attr_memory_id,
            description="AgentCore Memory ID"
        )

        CfnOutput(
            self,
            "MemoryArn",
            value=memory.memory_arn,
            description="AgentCore Memory ARN"
        )
