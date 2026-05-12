"""
Stack 03: Lambda S2S Handler with Response Streaming for Nova Sonic.

Uses Lambda Function URL with InvokeMode.RESPONSE_STREAM (new AWS feature)
for real-time bidirectional audio streaming. This is simpler and more
efficient than WebSocket API + Lambda proxy.

Security: IAM authentication + Cognito identity pool for secure access.
"""
import os
from aws_cdk import (
    Stack,
    CfnOutput,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_cognito as cognito,
    aws_ssm as ssm,
    Duration,
    RemovalPolicy,
)
from constructs import Construct


class LambdaStreamingStack(Stack):
    """Lambda S2S Handler with Response Streaming Stack."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        allowed_origins: list[str] = None,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # CORS origins - must be specified for production
        if allowed_origins is None:
            raise ValueError(
                "allowed_origins must be specified. "
                "Pass frontend domain(s) like ['https://yourdomain.com'] "
                "Never use ['*'] in production."
            )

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

        # Cognito User Pool for authentication
        user_pool = cognito.UserPool(
            self,
            "UserPool",
            user_pool_name="PracticeSpeaking-Users",
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(email=True),
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
            password_policy=cognito.PasswordPolicy(
                min_length=8,
                require_lowercase=True,
                require_uppercase=True,
                require_digits=True,
                require_symbols=True,
            ),
            account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
            removal_policy=RemovalPolicy.DESTROY,  # For demo - use RETAIN in production
        )

        # User Pool Client (for frontend)
        user_pool_client = user_pool.add_client(
            "WebClient",
            user_pool_client_name="PracticeSpeaking-WebClient",
            auth_flows=cognito.AuthFlow(
                user_password=True,
                user_srp=True,
            ),
            generate_secret=False,  # Public client (browser)
        )

        # Cognito Identity Pool (for IAM credentials)
        identity_pool = cognito.CfnIdentityPool(
            self,
            "IdentityPool",
            identity_pool_name="PracticeSpeakingIdentityPool",
            allow_unauthenticated_identities=False,
            cognito_identity_providers=[
                cognito.CfnIdentityPool.CognitoIdentityProviderProperty(
                    client_id=user_pool_client.user_pool_client_id,
                    provider_name=user_pool.user_pool_provider_name,
                )
            ],
        )

        # IAM role for authenticated users
        authenticated_role = iam.Role(
            self,
            "CognitoAuthenticatedRole",
            assumed_by=iam.FederatedPrincipal(
                "cognito-identity.amazonaws.com",
                conditions={
                    "StringEquals": {
                        "cognito-identity.amazonaws.com:aud": identity_pool.ref
                    },
                    "ForAnyValue:StringLike": {
                        "cognito-identity.amazonaws.com:amr": "authenticated"
                    },
                },
                assume_role_action="sts:AssumeRoleWithWebIdentity",
            ),
        )

        # Attach role to identity pool
        cognito.CfnIdentityPoolRoleAttachment(
            self,
            "IdentityPoolRoleAttachment",
            identity_pool_id=identity_pool.ref,
            roles={
                "authenticated": authenticated_role.role_arn,
            },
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

        # Lambda Function URL with IAM authentication + Response Streaming
        function_url = s2s_handler.add_function_url(
            auth_type=lambda_.FunctionUrlAuthType.AWS_IAM,  # Requires AWS Signature V4
            invoke_mode=lambda_.InvokeMode.RESPONSE_STREAM,  # Enable streaming
            cors=lambda_.FunctionUrlCorsOptions(
                allowed_origins=allowed_origins,  # Must be specified - no wildcards
                allowed_methods=[lambda_.HttpMethod.POST],
                allowed_headers=[
                    "Content-Type",
                    "Authorization",
                    "X-Amz-Date",
                    "X-Amz-Security-Token",
                ],
                expose_headers=["X-Amzn-RequestId"],
                max_age=Duration.hours(1),
            ),
        )

        # Grant authenticated Cognito users permission to invoke Lambda
        s2s_handler.grant_invoke_url(authenticated_role)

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

        # Store configuration in SSM for frontend
        ssm.StringParameter(
            self,
            "FunctionUrlParameter",
            parameter_name="/practice-speaking/lambda/function-url",
            string_value=function_url.url,
            description="Lambda Function URL with IAM auth + Response Streaming",
        ).apply_removal_policy(RemovalPolicy.DESTROY)

        ssm.StringParameter(
            self,
            "UserPoolIdParameter",
            parameter_name="/practice-speaking/cognito/user-pool-id",
            string_value=user_pool.user_pool_id,
            description="Cognito User Pool ID",
        ).apply_removal_policy(RemovalPolicy.DESTROY)

        ssm.StringParameter(
            self,
            "UserPoolClientIdParameter",
            parameter_name="/practice-speaking/cognito/client-id",
            string_value=user_pool_client.user_pool_client_id,
            description="Cognito User Pool Client ID",
        ).apply_removal_policy(RemovalPolicy.DESTROY)

        ssm.StringParameter(
            self,
            "IdentityPoolIdParameter",
            parameter_name="/practice-speaking/cognito/identity-pool-id",
            string_value=identity_pool.ref,
            description="Cognito Identity Pool ID",
        ).apply_removal_policy(RemovalPolicy.DESTROY)

        # Stack outputs
        CfnOutput(
            self,
            "LambdaFunctionUrl",
            value=function_url.url,
            description="Lambda Function URL (requires IAM auth)",
        )

        CfnOutput(
            self,
            "UserPoolId",
            value=user_pool.user_pool_id,
            description="Cognito User Pool ID",
        )

        CfnOutput(
            self,
            "UserPoolClientId",
            value=user_pool_client.user_pool_client_id,
            description="Cognito User Pool Client ID",
        )

        CfnOutput(
            self,
            "IdentityPoolId",
            value=identity_pool.ref,
            description="Cognito Identity Pool ID",
        )
