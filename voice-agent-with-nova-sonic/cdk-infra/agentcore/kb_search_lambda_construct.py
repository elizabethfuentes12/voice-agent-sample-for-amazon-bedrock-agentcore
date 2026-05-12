"""
Lambda function for Knowledge Base search.
Invoked by AgentCore Runtime tool.
"""
from aws_cdk import (
    Duration,
    aws_lambda as lambda_,
    aws_iam as iam,
)
from constructs import Construct
import os


class KBSearchLambda(Construct):
    """Lambda function for Knowledge Base retrieval."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        kb_id: str,
        kb_arn: str,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # IAM role for Lambda
        lambda_role = iam.Role(
            self,
            "LambdaRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                )
            ],
        )

        # Grant KB retrieve permissions
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:Retrieve",
                    "bedrock:RetrieveAndGenerate",
                ],
                resources=[kb_arn],
            )
        )

        # Lambda function
        lambda_code_path = os.path.join(
            os.path.dirname(__file__),
            "kb_search_lambda"
        )

        self.function = lambda_.Function(
            self,
            "Function",
            function_name="PracticeSpeaking-KBSearch",
            description="Knowledge Base search - invoked by AgentCore tool for story retrieval",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="lambda_function.lambda_handler",
            code=lambda_.Code.from_asset(lambda_code_path),
            role=lambda_role,
            timeout=Duration.seconds(30),
            memory_size=256,
            environment={
                "KNOWLEDGE_BASE_ID": kb_id,
            },
        )

        # Expose function ARN and name
        self.function_arn = self.function.function_arn
        self.function_name = self.function.function_name
