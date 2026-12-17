"""
AgentCore Memory Stack - Creates only Memory with semantic, preference and summary strategies.
"""
from aws_cdk import Stack, CfnOutput
from constructs import Construct
from agentcore_constructs.agentcore_memory import AgentCoreMemory, SUMMARY_NAMESPACE


class AgentCoreStack(Stack):
    """
    Stack 2: AgentCore Memory only.
    Creates Memory with three strategies:
    - SemanticMemoryStrategy: /facts/{actorId}/ namespace
    - UserPreferenceMemoryStrategy: /preferences/{actorId}/ namespace
    - SummaryMemoryStrategy: /summaries/{actorId}/{sessionId}/ namespace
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

        CfnOutput(
            self,
            "SummaryNamespace",
            value=SUMMARY_NAMESPACE,
            description="Namespace template of session summaries (fill actorId and sessionId)"
        )
