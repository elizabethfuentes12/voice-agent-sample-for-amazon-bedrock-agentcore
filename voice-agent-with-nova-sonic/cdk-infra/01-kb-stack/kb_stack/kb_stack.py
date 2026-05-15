"""
Knowledge Base Stack - Creates KB with S3 Vectors, saves KB ID to SSM.
This stack runs FIRST and exports KB ID for the AgentCore stack.
"""
from aws_cdk import (
    Stack,
    CfnOutput,
    Duration,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_ssm as ssm,
)
from constructs import Construct
from knowledge_base.knowledge_base_s3 import KnowledgeBaseS3


class KnowledgeBaseStack(Stack):
    """
    Stack 1: Knowledge Base with S3 Vectors.
    Exports KB ID via SSM Parameter Store for AgentCore stack to consume.
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create Knowledge Base with S3 Vectors
        kb = KnowledgeBaseS3(self, "KB")

        # Create Lambda function to search Knowledge Base
        kb_search_lambda = lambda_.Function(
            self,
            "KBSearchFunction",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="lambda_function.lambda_handler",
            code=lambda_.Code.from_asset("lambdas/code/kb_search"),
            timeout=Duration.seconds(30),
            environment={
                "KB_ID": kb.knowledge_base.attr_knowledge_base_id,
            },
        )

        # Grant Lambda permission to retrieve from KB
        kb_id = kb.knowledge_base.attr_knowledge_base_id
        region = Stack.of(self).region
        account = Stack.of(self).account

        kb_search_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=["bedrock:Retrieve"],
                resources=[
                    f"arn:aws:bedrock:{region}:{account}:knowledge-base/{kb_id}"
                ],
            )
        )

        # Export Lambda ARN to SSM for AgentCore stack
        ssm.StringParameter(
            self,
            "KBSearchLambdaArnParameter",
            parameter_name="/practice-speaking-v3/kb/search-lambda-arn",
            string_value=kb_search_lambda.function_arn,
            description="ARN of Lambda function to search Knowledge Base",
        )

        # Output Lambda ARN
        CfnOutput(
            self,
            "KBSearchLambdaArn",
            value=kb_search_lambda.function_arn,
            description="ARN of KB Search Lambda function",
        )

        # Export KB ID to SSM for AgentCore stack to read
        # NOTE: KnowledgeBaseS3 construct already creates:
        # - SSM Parameter: /practice-speaking/knowledge-base/kb-id
        # - CfnOutputs: KnowledgeBaseId, StoriesBucketName, VectorsBucketName, VectorIndexArn
        # No need to duplicate outputs here
