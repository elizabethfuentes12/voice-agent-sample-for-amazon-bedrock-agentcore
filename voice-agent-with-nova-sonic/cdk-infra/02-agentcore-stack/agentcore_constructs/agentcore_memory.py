"""
AgentCore Memory Construct.
Creates memory with semantic and user preference strategies.
"""
from aws_cdk import RemovalPolicy, aws_bedrockagentcore as bedrockagentcore, aws_ssm as ssm, aws_iam as iam
from constructs import Construct

MEMORY_EXPIRY_DAYS = 3


class AgentCoreMemory(Construct):
    """AgentCore Memory with semantic and user preference strategies."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create execution role for Memory
        memory_role = iam.Role(
            self,
            "MemoryExecutionRole",
            assumed_by=iam.ServicePrincipal("bedrock-agentcore.amazonaws.com"),
            description="Execution role for AgentCore Memory",
        )

        memory_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream",
                    "bedrock-agentcore:CreateEvent",
                    "bedrock-agentcore:GetEvent",
                    "bedrock-agentcore:ListEvents",
                    "bedrock-agentcore:RetrieveMemoryRecords",
                    "bedrock-agentcore:ListMemoryRecords",
                    "bedrock-agentcore:DeleteMemoryRecord",
                ],
                resources=["*"],
            )
        )

        # Create Memory with two strategies
        self.memory = bedrockagentcore.CfnMemory(
            self,
            "Memory",
            name="PracticeSpeakingMemoryV3",
            description="Long-term memory for Practice Speaking V3 agent — stores conversation history and learning preferences",
            event_expiry_duration=MEMORY_EXPIRY_DAYS,
            memory_execution_role_arn=memory_role.role_arn,
            memory_strategies=[
                # Semantic memory for lesson progress and learning facts
                bedrockagentcore.CfnMemory.MemoryStrategyProperty(
                    semantic_memory_strategy=bedrockagentcore.CfnMemory.SemanticMemoryStrategyProperty(
                        name="LearningProgressV3",
                        description="Tracks lesson completion, vocabulary learned, pronunciation improvements, grammar corrections, and skill development over time",
                        namespaces=["/facts/{actorId}/"],
                    )
                ),
                # User preference memory for learning style and goals
                bedrockagentcore.CfnMemory.MemoryStrategyProperty(
                    user_preference_memory_strategy=bedrockagentcore.CfnMemory.UserPreferenceMemoryStrategyProperty(
                        name="StudentPreferencesV3",
                        description="Stores student's learning goals (TOEFL/Cambridge prep), preferred lesson topics, English level, and conversation style preferences",
                        namespaces=["/preferences/{actorId}/"],
                    )
                ),
            ],
        )
        self.memory.apply_removal_policy(RemovalPolicy.DESTROY)

        # Store Memory ID in SSM for runtime access
        self.memory_id_param = ssm.StringParameter(
            self,
            "MemoryIdParam",
            parameter_name="/practice-speaking-v3/agentcore/memory-id",
            string_value=self.memory.attr_memory_id,
            description="AgentCore Memory ID",
        )

        # Expose memory ARN for IAM permissions
        self.memory_arn = self.memory.attr_memory_arn

    @property
    def memory_id(self) -> str:
        return self.memory.attr_memory_id
