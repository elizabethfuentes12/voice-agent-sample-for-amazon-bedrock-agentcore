"""
IAM Role for AgentCore Runtime.
Grants permissions for Memory, Knowledge Base, Location Service, and CloudWatch Logs.
"""
from aws_cdk import aws_iam as iam, Stack
from constructs import Construct


class AgentCoreRole(Construct):
    """IAM role for AgentCore Runtime with necessary permissions."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        memory_arn: str,
        kb_arn: str = None,  # Optional
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        stk = Stack.of(self)
        region = stk.region
        account = stk.account

        # Base trust policy for AgentCore Runtime
        self.role = iam.Role(
            self,
            "Role",
            assumed_by=iam.ServicePrincipal("bedrock-agentcore.amazonaws.com"),
            description="Execution role for Practice Speaking AgentCore Runtime",
        )

        # CloudWatch Logs - required for agent logging
        self.role.add_to_policy(
            iam.PolicyStatement(
                sid="CloudWatchLogs",
                effect=iam.Effect.ALLOW,
                actions=[
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents",
                ],
                resources=[
                    f"arn:aws:logs:{region}:{account}:log-group:/aws/bedrock-agentcore/*"
                ],
            )
        )

        # AgentCore Memory - read/write access
        self.role.add_to_policy(
            iam.PolicyStatement(
                sid="AgentCoreMemory",
                effect=iam.Effect.ALLOW,
                actions=[
                    "bedrock-agentcore:CreateEvent",
                    "bedrock-agentcore:GetEvent",
                    "bedrock-agentcore:ListEvents",
                    "bedrock-agentcore:RetrieveMemoryRecords",
                    "bedrock-agentcore:ListMemoryRecords",
                    "bedrock-agentcore:DeleteMemoryRecord",
                    "bedrock-agentcore:ListSessions",
                    "bedrock-agentcore:ListActors",
                ],
                resources=["*"],  # AgentCore actions don't support resource-level permissions yet
            )
        )

        # Bedrock Knowledge Base - retrieve documents (only if KB exists)
        if kb_arn:
            self.role.add_to_policy(
                iam.PolicyStatement(
                    sid="BedrockKnowledgeBase",
                    effect=iam.Effect.ALLOW,
                    actions=[
                        "bedrock:Retrieve",
                        "bedrock:RetrieveAndGenerate",
                    ],
                    resources=[kb_arn],
                )
            )

        # Bedrock Model Invocation - for Strands Agent (foundation models and inference profiles in all regions)
        self.role.add_to_policy(
            iam.PolicyStatement(
                sid="BedrockModelInvocation",
                effect=iam.Effect.ALLOW,
                actions=[
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream",
                ],
                resources=[
                    "arn:aws:bedrock:*::foundation-model/anthropic.claude-*",
                    f"arn:aws:bedrock:*:{account}:inference-profile/*",
                ],
            )
        )
