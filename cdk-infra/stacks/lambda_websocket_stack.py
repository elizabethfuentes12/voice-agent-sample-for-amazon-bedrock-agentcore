"""
Stack 03: Lambda S2S Handler with Response Streaming for Nova Sonic.

Uses Lambda Function URL with InvokeMode.RESPONSE_STREAM (new AWS feature)
for real-time bidirectional audio streaming. This is simpler and more
efficient than WebSocket API + Lambda proxy.

Based on workshop example but adapted for Lambda response streaming.
"""
import os
from aws_cdk import (
    Stack,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_ssm as ssm,
    Duration,
    RemovalPolicy,
)
from constructs import Construct


class LambdaStreamingStack(Stack):
    """Lambda S2S Handler with Response Streaming Stack."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Get AgentCore Runtime ARN from SSM (Stack 02)
        agentcore_runtime_arn = ssm.StringParameter.value_from_lookup(
            self,
            "/practice-speaking-v2/agentcore/runtime-arn",
        )

        # Get Stories Bucket Name from SSM (Stack 01)
        stories_bucket_name = ssm.StringParameter.value_from_lookup(
            self,
            "/practice-speaking-v2/knowledge-base/stories-bucket",
        )

        # Lambda S2S Handler with Response Streaming
        s2s_handler = lambda_.Function(
            self,
            "S2sHandler",
            function_name="PracticeSpeaking-S2sStreaming",
            description="Nova Sonic S2S streaming handler - invokes AgentCore for English practice conversations",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="index.lambda_handler",
            code=lambda_.Code.from_asset(
                os.path.join(os.path.dirname(os.path.dirname(__file__)), "lambdas", "s2s_handler")
            ),
            timeout=Duration.minutes(15),  # Maximum for response streaming
            memory_size=1024,  # More memory for streaming
            environment={
                "AGENTCORE_RUNTIME_ARN": agentcore_runtime_arn,
                "STORIES_BUCKET_NAME": stories_bucket_name,
            },
        )

        # Lambda Function URL with Response Streaming (KEY FEATURE!)
        function_url = s2s_handler.add_function_url(
            auth_type=lambda_.FunctionUrlAuthType.NONE,  # Public access for demo
            invoke_mode=lambda_.InvokeMode.RESPONSE_STREAM,  # Enable streaming
            cors=lambda_.FunctionUrlCorsOptions(
                allowed_origins=["*"],  # Allow all origins for demo
                allowed_methods=[lambda_.HttpMethod.POST],
                allowed_headers=["*"],
                max_age=Duration.hours(1),
            ),
        )

        # Bedrock permissions (Nova Sonic)
        s2s_handler.add_to_role_policy(
            iam.PolicyStatement(
                sid="BedrockNovaSonic",
                effect=iam.Effect.ALLOW,
                actions=[
                    "bedrock:InvokeModelWithBidirectionalStream",
                ],
                resources=[
                    f"arn:aws:bedrock:{self.region}::foundation-model/amazon.nova-sonic-v1:0",
                ],
            )
        )

        # AgentCore permissions
        s2s_handler.add_to_role_policy(
            iam.PolicyStatement(
                sid="AgentCoreInvoke",
                effect=iam.Effect.ALLOW,
                actions=[
                    "bedrock-agentcore:InvokeAgentRuntime",
                ],
                resources=[agentcore_runtime_arn],
            )
        )

        # S3 permissions (read stories)
        s2s_handler.add_to_role_policy(
            iam.PolicyStatement(
                sid="S3ReadStories",
                effect=iam.Effect.ALLOW,
                actions=[
                    "s3:GetObject",
                    "s3:ListBucket",
                ],
                resources=[
                    f"arn:aws:s3:::{stories_bucket_name}",
                    f"arn:aws:s3:::{stories_bucket_name}/*",
                ],
            )
        )

        # Store Lambda Function URL in SSM
        ssm.StringParameter(
            self,
            "FunctionUrlParameter",
            parameter_name="/practice-speaking/lambda/function-url",
            string_value=function_url.url,
            description="Lambda Function URL with Response Streaming for Practice Speaking",
        ).apply_removal_policy(RemovalPolicy.DESTROY)
