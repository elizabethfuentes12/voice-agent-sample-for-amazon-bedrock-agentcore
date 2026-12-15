"""
AgentCore Memory Construct.
Creates memory with semantic, user preference and summary strategies.
"""
from aws_cdk import RemovalPolicy, aws_bedrockagentcore as bedrockagentcore, aws_ssm as ssm
from constructs import Construct

MEMORY_EXPIRY_DAYS = 3
SUMMARY_NAMESPACE = "/summaries/{actorId}/{sessionId}/"


class AgentCoreMemory(Construct):
    """AgentCore Memory with semantic, user preference and summary strategies."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Built-in strategies use AgentCore-managed models, so no execution role is needed
        self.memory = bedrockagentcore.CfnMemory(
            self,
            "Memory",
            name="PracticeSpeakingMemoryV3",
            description="Long-term memory for Practice Speaking V3 agent — stores conversation history and learning preferences",
            event_expiry_duration=MEMORY_EXPIRY_DAYS,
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
                # Summary memory: summary chunks plus one full session summary per session
                bedrockagentcore.CfnMemory.MemoryStrategyProperty(
                    summary_memory_strategy=bedrockagentcore.CfnMemory.SummaryMemoryStrategyProperty(
                        name="SessionSummariesV3",
                        description="Summarizes each practice session: story practiced, corrections given, and where the student left off",
                        namespace_templates=[SUMMARY_NAMESPACE],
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
