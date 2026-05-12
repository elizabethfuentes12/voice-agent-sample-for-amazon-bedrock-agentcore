"""
AgentCore Stack - Creates Memory and Runtime with optional KB integration.
Deploy after Stack 01 (Knowledge Base) and set KB_ID env var.
"""
import os
from aws_cdk import Stack, CfnOutput
from constructs import Construct
from agentcore import AgentCoreMemory, AgentCoreRole, AgentCoreDeployment
from agentcore.kb_search_lambda_construct import KBSearchLambda


class AgentCoreStack(Stack):
    """
    Stack 2: AgentCore Memory and Runtime.
    Deploy after Stack 01 and set KB_ID environment variable.
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        stk = Stack.of(self)
        region = stk.region
        account = stk.account

        # Get configuration from environment variables
        kb_id = os.environ.get("KB_ID", "")
        model_id = os.environ.get("MODEL_ID", "us.anthropic.claude-sonnet-4-20250514-v1:0")
        facts_strategy_id = os.environ.get("FACTS_STRATEGY_ID", "")
        preferences_strategy_id = os.environ.get("PREFERENCES_STRATEGY_ID", "")

        kb_arn = f"arn:aws:bedrock:{region}:{account}:knowledge-base/{kb_id}" if kb_id else None

        if kb_id:
            print(f"✓ Using Knowledge Base ID: {kb_id}")
        else:
            print("⚠️  KB_ID not set - agent will deploy without KB access")

        print(f"✓ Using Model ID: {model_id}")

        # AgentCore Memory and Runtime
        # Step 1: Create Memory
        memory = AgentCoreMemory(self, "Memory")

        # Step 2: Create KB Search Lambda (if KB exists)
        kb_search_lambda = None
        if kb_id and kb_arn:
            kb_search_lambda = KBSearchLambda(
                self,
                "KBSearchLambda",
                kb_id=kb_id,
                kb_arn=kb_arn,
            )

        # Step 3: Create IAM role with all permissions
        agent_role = AgentCoreRole(
            self,
            "AgentRole",
            memory_arn=memory.memory_arn,
            kb_arn=kb_arn,  # Not needed for Runtime (Lambda has KB access)
        )

        # Grant Runtime permission to invoke KB Search Lambda
        if kb_search_lambda:
            kb_search_lambda.function.grant_invoke(agent_role.role)

        # Step 4: Deploy AgentCore Runtime
        # Strategy IDs passed from environment variables (obtained after first deploy)
        agent = AgentCoreDeployment(
            self,
            "Agent",
            role=agent_role.role,
            memory_id=memory.memory.attr_memory_id,
            facts_strategy_id=facts_strategy_id,  # From FACTS_STRATEGY_ID env var
            preferences_strategy_id=preferences_strategy_id,  # From PREFERENCES_STRATEGY_ID env var
            kb_id=kb_id,  # From KB_ID env var
            model_id=model_id,  # From MODEL_ID env var
            kb_search_lambda_arn=kb_search_lambda.function_arn if kb_search_lambda else None,
        )

        # Add explicit dependency to ensure Memory is created before Runtime
        agent.runtime.node.add_dependency(memory.memory)

        # Outputs
        CfnOutput(
            self,
            "StackRegion",
            value=region,
            description="AWS Region for deployment"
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

        if kb_id:
            CfnOutput(
                self,
                "KnowledgeBaseId",
                value=kb_id,
                description="Knowledge Base ID (from environment)"
            )

        if kb_search_lambda:
            CfnOutput(
                self,
                "KBSearchLambdaArn",
                value=kb_search_lambda.function_arn,
                description="Lambda ARN for KB search (invoked by agent tool)"
            )
