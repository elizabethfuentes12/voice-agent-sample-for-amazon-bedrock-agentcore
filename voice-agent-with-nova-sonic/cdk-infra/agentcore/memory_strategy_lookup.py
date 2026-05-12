"""
Custom Resource to retrieve AgentCore Memory Strategy IDs after creation.

AgentCore Memory strategies are created by CfnMemory but their IDs are only
available via AWS API calls. This Custom Resource fetches them automatically
during deployment, eliminating manual post-deployment steps.
"""
import json
from aws_cdk import (
    Duration,
    CustomResource,
    custom_resources as cr,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_logs as logs,
)
from constructs import Construct


class MemoryStrategyLookup(Construct):
    """
    Custom Resource to lookup AgentCore Memory Strategy IDs.

    Queries the Bedrock AgentCore API to find strategy IDs by name,
    making them available for AgentCore Runtime configuration.
    """

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        memory_id: str,
        strategy_names: list[str],
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Lambda function to query AgentCore Memory API
        lookup_handler = lambda_.Function(
            self,
            "LookupHandler",
            function_name="PracticeSpeaking-MemoryStrategyLookup",
            description="Custom Resource to fetch AgentCore Memory Strategy IDs",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=lambda_.Code.from_inline(
                """
import boto3
import json
import logging
import cfnresponse

logger = logging.getLogger()
logger.setLevel(logging.INFO)

def handler(event, context):
    logger.info(f"Event: {json.dumps(event)}")

    try:
        memory_id = event['ResourceProperties']['MemoryId']
        strategy_names = event['ResourceProperties']['StrategyNames']
        region = event['ResourceProperties']['Region']

        if event['RequestType'] in ['Create', 'Update']:
            client = boto3.client('bedrock-agentcore', region_name=region)

            # Get memory to list strategies
            response = client.get_memory(memoryId=memory_id)
            strategies = response.get('memory', {}).get('memoryStrategies', [])

            logger.info(f"Found {len(strategies)} strategies")

            # Build strategy ID map
            strategy_ids = {}
            for strategy in strategies:
                strategy_name = strategy.get('strategyName', '')
                strategy_id = strategy.get('memoryStrategyId', '')

                # Check if this is one of the requested strategies
                for requested_name in strategy_names:
                    if requested_name in strategy_name:
                        strategy_ids[requested_name] = strategy_id
                        logger.info(f"Found {requested_name}: {strategy_id}")

            # Verify all requested strategies were found
            for name in strategy_names:
                if name not in strategy_ids:
                    logger.error(f"Strategy '{name}' not found in memory")
                    cfnresponse.send(
                        event, context, cfnresponse.FAILED,
                        {}, reason=f"Strategy '{name}' not found"
                    )
                    return

            cfnresponse.send(
                event, context, cfnresponse.SUCCESS,
                strategy_ids
            )

        elif event['RequestType'] == 'Delete':
            # Nothing to clean up
            cfnresponse.send(event, context, cfnresponse.SUCCESS, {})

    except Exception as e:
        logger.error(f"Error: {str(e)}", exc_info=True)
        cfnresponse.send(
            event, context, cfnresponse.FAILED,
            {}, reason=str(e)
        )
"""
            ),
            timeout=Duration.seconds(60),
            memory_size=256,
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        # Grant permission to read AgentCore Memory
        lookup_handler.add_to_role_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock-agentcore:GetMemory",
                    "bedrock-agentcore:ListMemoryRecords",
                ],
                resources=[
                    f"arn:aws:bedrock-agentcore:{self.stack.region}:{self.stack.account}:memory/{memory_id}"
                ],
            )
        )

        # Custom Resource Provider
        provider = cr.Provider(
            self,
            "Provider",
            on_event_handler=lookup_handler,
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        # Custom Resource
        self.custom_resource = CustomResource(
            self,
            "Resource",
            service_token=provider.service_token,
            properties={
                "MemoryId": memory_id,
                "StrategyNames": strategy_names,
                "Region": self.stack.region,
            },
        )

    def get_strategy_id(self, strategy_name: str) -> str:
        """Get the strategy ID for a given strategy name."""
        return self.custom_resource.get_att_string(strategy_name)
