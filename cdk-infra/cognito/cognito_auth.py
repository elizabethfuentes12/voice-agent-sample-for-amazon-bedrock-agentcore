"""
Amazon Cognito User Pool for student authentication.
Provides actor_id (Cognito sub) for AgentCore Memory isolation.
"""
from aws_cdk import (
    Stack,
    RemovalPolicy,
    Duration,
    aws_cognito as cognito,
    aws_ssm as ssm,
    CfnOutput,
)
from constructs import Construct


class CognitoAuth(Construct):
    """Cognito User Pool for Practice Speaking students."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        stk = Stack.of(self)

        # User Pool for students
        self.user_pool = cognito.UserPool(
            self,
            "UserPool",
            user_pool_name="practice-speaking-students",
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(
                email=True,
                username=False,  # Use email as username
            ),
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
            standard_attributes=cognito.StandardAttributes(
                email=cognito.StandardAttribute(required=True, mutable=False),
                given_name=cognito.StandardAttribute(required=True, mutable=True),
                family_name=cognito.StandardAttribute(required=False, mutable=True),
            ),
            custom_attributes={
                # Track student's learning level
                "english_level": cognito.StringAttribute(
                    min_len=1,
                    max_len=20,
                    mutable=True,
                ),
                # Track learning goals
                "learning_goal": cognito.StringAttribute(
                    min_len=1,
                    max_len=50,
                    mutable=True,
                ),
            },
            password_policy=cognito.PasswordPolicy(
                min_length=8,
                require_lowercase=True,
                require_uppercase=True,
                require_digits=True,
                require_symbols=False,
            ),
            account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # App Client for React frontend
        self.user_pool_client = self.user_pool.add_client(
            "WebClient",
            user_pool_client_name="practice-speaking-web",
            auth_flows=cognito.AuthFlow(
                user_password=True,
                user_srp=True,  # Secure Remote Password (recommended)
            ),
            o_auth=cognito.OAuthSettings(
                flows=cognito.OAuthFlows(
                    authorization_code_grant=True,
                    implicit_code_grant=False,  # Less secure, avoid
                ),
                scopes=[
                    cognito.OAuthScope.EMAIL,
                    cognito.OAuthScope.OPENID,
                    cognito.OAuthScope.PROFILE,
                ],
                callback_urls=[
                    "http://localhost:3000/callback",  # Dev
                    # Production URL will be added via CloudFront
                ],
                logout_urls=[
                    "http://localhost:3000",  # Dev
                ],
            ),
            access_token_validity=Duration.minutes(60),
            id_token_validity=Duration.minutes(60),
            refresh_token_validity=Duration.days(30),
            prevent_user_existence_errors=True,
        )

        # Identity Pool for AWS credentials (WebSocket authorization)
        self.identity_pool = cognito.CfnIdentityPool(
            self,
            "IdentityPool",
            identity_pool_name="practice-speaking-identity",
            allow_unauthenticated_identities=False,
            cognito_identity_providers=[
                cognito.CfnIdentityPool.CognitoIdentityProviderProperty(
                    client_id=self.user_pool_client.user_pool_client_id,
                    provider_name=self.user_pool.user_pool_provider_name,
                )
            ],
        )
        self.identity_pool.apply_removal_policy(RemovalPolicy.DESTROY)

        # Store User Pool ID in SSM
        self.user_pool_id_param = ssm.StringParameter(
            self,
            "UserPoolIdParam",
            parameter_name="/practice-speaking/cognito/user-pool-id",
            string_value=self.user_pool.user_pool_id,
            description="Cognito User Pool ID",
        )
        self.user_pool_id_param.apply_removal_policy(RemovalPolicy.DESTROY)

        # Store Client ID in SSM
        self.client_id_param = ssm.StringParameter(
            self,
            "ClientIdParam",
            parameter_name="/practice-speaking/cognito/client-id",
            string_value=self.user_pool_client.user_pool_client_id,
            description="Cognito App Client ID",
        )
        self.client_id_param.apply_removal_policy(RemovalPolicy.DESTROY)

        # Store Identity Pool ID in SSM
        self.identity_pool_id_param = ssm.StringParameter(
            self,
            "IdentityPoolIdParam",
            parameter_name="/practice-speaking/cognito/identity-pool-id",
            string_value=self.identity_pool.ref,
            description="Cognito Identity Pool ID",
        )
        self.identity_pool_id_param.apply_removal_policy(RemovalPolicy.DESTROY)

        # Outputs for frontend configuration
        CfnOutput(
            scope,
            "UserPoolId",
            value=self.user_pool.user_pool_id,
            description="Cognito User Pool ID (for React app config)",
        )

        CfnOutput(
            scope,
            "UserPoolClientId",
            value=self.user_pool_client.user_pool_client_id,
            description="Cognito App Client ID (for React app config)",
        )

        CfnOutput(
            scope,
            "IdentityPoolId",
            value=self.identity_pool.ref,
            description="Cognito Identity Pool ID (for AWS SDK credentials)",
        )

        # Expose attributes
        self.user_pool_id = self.user_pool.user_pool_id
        self.user_pool_arn = self.user_pool.user_pool_arn
        self.user_pool_client_id = self.user_pool_client.user_pool_client_id
