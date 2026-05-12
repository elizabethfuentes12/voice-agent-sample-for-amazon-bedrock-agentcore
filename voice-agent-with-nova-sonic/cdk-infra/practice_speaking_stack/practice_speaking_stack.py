"""
Practice Speaking Stack - Main CDK Stack (LEAN - wires constructs only).
Following user's CDK Python conventions: every service in its own folder.
"""
from aws_cdk import Stack, CfnOutput
from constructs import Construct

# Import constructs (will be added in phases)
from databases import SessionTables
from agentcore import AgentCoreMemory, AgentCoreRole, AgentCoreDeployment
from knowledge_bases.knowledge_base_s3 import KnowledgeBaseS3
# from cognito import CognitoAuth  # Phase 5: Add after testing Lambda
# from lambdas import PracticeSpeakingLambdas  # Phase 3
# from layers import Layers
# from api_gateway import WebSocketAPI  # Phase 4
# from frontend import Frontend  # Phase 6


class PracticeSpeakingStack(Stack):
    """
    Main stack that wires all constructs together.
    Follows LEAN principle: no resource definitions inline, only wiring.
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        stk = Stack.of(self)
        region = stk.region
        account = stk.account

        # Phase 1: Infrastructure Setup
        tables = SessionTables(self, "Tables")

        # Phase 2: AgentCore Runtime + Memory + Knowledge Base (S3 Vectors)
        # IMPORTANT: Create KB and Memory FIRST, then AgentCore Runtime
        # (Runtime needs KB ID and Memory ID in environment variables)

        # Step 1: Create Memory
        memory = AgentCoreMemory(self, "Memory")

        # Step 2: Create Knowledge Base (needs to complete before Runtime)
        kb = KnowledgeBaseS3(self, "KB")  # S3 Vectors - economical option

        # Step 3: Create IAM role with all permissions
        agent_role = AgentCoreRole(
            self,
            "AgentRole",
            memory_arn=memory.memory_arn,
            kb_arn=kb.kb_arn,
        )

        # Step 4: Deploy AgentCore Runtime (depends on Memory + KB)
        # Note: Strategy IDs will be obtained post-deployment via AWS CLI
        agent = AgentCoreDeployment(
            self,
            "Agent",
            role=agent_role.role,
            memory_id=memory.memory.attr_memory_id,
            facts_strategy_id="placeholder-facts-strategy",  # Updated post-deploy
            preferences_strategy_id="placeholder-preferences-strategy",  # Updated post-deploy
            kb_id=kb.kb_id,
        )

        # Add explicit dependency to ensure KB is created before Runtime
        agent.runtime.node.add_dependency(kb.knowledge_base)
        agent.runtime.node.add_dependency(memory.memory)

        # Phase 3: Lambda S2S Handler
        # layers = Layers(self, "Layers")
        # lambdas = PracticeSpeakingLambdas(
        #     self, "Lambdas",
        #     layers=layers,
        #     agent_runtime_arn=agent.runtime_arn,
        #     session_table=tables.sessions
        # )

        # Phase 5: API Gateway WebSocket
        # ws_api = WebSocketAPI(self, "WebSocketAPI", s2s_handler=lambdas.s2s_handler)

        # Phase 6: Frontend
        # frontend = Frontend(self, "Frontend", ws_api_url=ws_api.api_endpoint)

        # Outputs
        CfnOutput(
            self,
            "StackRegion",
            value=region,
            description="AWS Region for deployment"
        )

        CfnOutput(
            self,
            "SessionsTableName",
            value=tables.sessions.table_name,
            description="DynamoDB table for WebSocket sessions"
        )

        CfnOutput(
            self,
            "AgentRuntimeArn",
            value=agent.runtime_arn,
            description="AgentCore Runtime ARN for Lambda invocation"
        )

        CfnOutput(
            self,
            "MemoryId",
            value=memory.memory.attr_memory_id,
            description="AgentCore Memory ID"
        )
