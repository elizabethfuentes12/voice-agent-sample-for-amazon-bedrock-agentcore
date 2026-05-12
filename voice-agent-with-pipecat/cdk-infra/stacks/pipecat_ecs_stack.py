"""
Stack 03: Pipecat on ECS Fargate with WebSocket support.

Deploys containerized Pipecat bot with modular audio pipeline:
- STT: Amazon Transcribe or Deepgram
- LLM: AgentCore Runtime (from Stack 02)
- TTS: ElevenLabs or Cartesia

Uses Application Load Balancer for WebSocket connections.
"""
import os
from aws_cdk import (
    Stack,
    CfnOutput,
    Duration,
    aws_ec2 as ec2,
    aws_ecs as ecs,
    aws_iam as iam,
    aws_elasticloadbalancingv2 as elbv2,
    aws_logs as logs,
    aws_ssm as ssm,
    aws_cognito as cognito,
    RemovalPolicy,
)
from constructs import Construct


class PipecatEcsStack(Stack):
    """Pipecat Bot on ECS Fargate with WebSocket support."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        allowed_origins: list[str] = None,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # CORS origins - must be specified
        if allowed_origins is None:
            allowed_origins = ["http://localhost:3000"]
            print("⚠️  ALLOWED_ORIGINS not set - defaulting to localhost:3000")

        # Get AgentCore Runtime ARN from SSM (Stack 02)
        agentcore_runtime_arn = ssm.StringParameter.value_from_lookup(
            self,
            "/practice-speaking-v2/agentcore/runtime-arn",
        )

        # Cognito User Pool for authentication
        user_pool = cognito.UserPool(
            self,
            "UserPool",
            user_pool_name="PracticeSpeaking-Pipecat-Users",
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
            removal_policy=RemovalPolicy.DESTROY,
        )

        user_pool_client = user_pool.add_client(
            "WebClient",
            user_pool_client_name="PracticeSpeaking-Pipecat-WebClient",
            auth_flows=cognito.AuthFlow(
                user_password=True,
                user_srp=True,
            ),
            generate_secret=False,
        )

        # VPC for ECS
        vpc = ec2.Vpc(
            self,
            "Vpc",
            max_azs=2,
            nat_gateways=1,  # Cost optimization
        )

        # ECS Cluster
        cluster = ecs.Cluster(
            self,
            "Cluster",
            vpc=vpc,
            cluster_name="PracticeSpeaking-Pipecat",
            container_insights=True,
        )

        # Task Execution Role (for pulling images, writing logs)
        execution_role = iam.Role(
            self,
            "TaskExecutionRole",
            assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AmazonECSTaskExecutionRolePolicy"
                )
            ],
        )

        # Task Role (for accessing AWS services from container)
        task_role = iam.Role(
            self,
            "TaskRole",
            assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"),
        )

        # Grant AgentCore Runtime access
        task_role.add_to_policy(
            iam.PolicyStatement(
                sid="AgentCoreInvoke",
                actions=["bedrock-agentcore:InvokeAgentRuntime"],
                resources=[agentcore_runtime_arn],
            )
        )

        # Grant Transcribe access (for STT)
        task_role.add_to_policy(
            iam.PolicyStatement(
                sid="TranscribeStreaming",
                actions=[
                    "transcribe:StartStreamTranscription",
                    "transcribe:StartStreamTranscriptionWebSocket",
                ],
                resources=["*"],
            )
        )

        # Task Definition
        task_definition = ecs.FargateTaskDefinition(
            self,
            "TaskDef",
            memory_limit_mib=2048,
            cpu=1024,
            execution_role=execution_role,
            task_role=task_role,
        )

        # Container (will build from Dockerfile)
        container = task_definition.add_container(
            "PipecatBot",
            image=ecs.ContainerImage.from_asset(
                os.path.join(
                    os.path.dirname(os.path.dirname(__file__)),
                    "pipecat-bot"
                )
            ),
            environment={
                "AGENTCORE_RUNTIME_ARN": agentcore_runtime_arn,
                "AWS_REGION": self.region,
                "ALLOWED_ORIGINS": ",".join(allowed_origins),
            },
            logging=ecs.LogDrivers.aws_logs(
                stream_prefix="pipecat",
                log_retention=logs.RetentionDays.ONE_WEEK,
            ),
            health_check=ecs.HealthCheck(
                command=["CMD-SHELL", "curl -f http://localhost:8080/health || exit 1"],
                interval=Duration.seconds(30),
                timeout=Duration.seconds(5),
                retries=3,
                start_period=Duration.seconds(60),
            ),
        )

        # Port mapping
        container.add_port_mappings(
            ecs.PortMapping(
                container_port=8080,
                protocol=ecs.Protocol.TCP,
            )
        )

        # ECS Service with ALB
        service = ecs.FargateService(
            self,
            "Service",
            cluster=cluster,
            task_definition=task_definition,
            desired_count=1,  # Start with 1, can autoscale later
            assign_public_ip=False,  # In private subnet
            health_check_grace_period=Duration.seconds(60),
        )

        # Application Load Balancer
        alb = elbv2.ApplicationLoadBalancer(
            self,
            "ALB",
            vpc=vpc,
            internet_facing=True,
        )

        # Target Group (for WebSocket)
        target_group = elbv2.ApplicationTargetGroup(
            self,
            "TargetGroup",
            vpc=vpc,
            port=8080,
            protocol=elbv2.ApplicationProtocol.HTTP,
            targets=[service],
            health_check=elbv2.HealthCheck(
                path="/health",
                interval=Duration.seconds(30),
                healthy_threshold_count=2,
                unhealthy_threshold_count=3,
            ),
            deregistration_delay=Duration.seconds(30),
        )

        # Listener (HTTP, upgrade to WebSocket)
        listener = alb.add_listener(
            "Listener",
            port=80,
            default_target_groups=[target_group],
        )

        # Store configuration in SSM
        ssm.StringParameter(
            self,
            "AlbDnsParameter",
            parameter_name="/practice-speaking-pipecat/alb/dns",
            string_value=alb.load_balancer_dns_name,
            description="ALB DNS for Pipecat WebSocket connections",
        ).apply_removal_policy(RemovalPolicy.DESTROY)

        ssm.StringParameter(
            self,
            "UserPoolIdParameter",
            parameter_name="/practice-speaking-pipecat/cognito/user-pool-id",
            string_value=user_pool.user_pool_id,
            description="Cognito User Pool ID",
        ).apply_removal_policy(RemovalPolicy.DESTROY)

        ssm.StringParameter(
            self,
            "UserPoolClientIdParameter",
            parameter_name="/practice-speaking-pipecat/cognito/client-id",
            string_value=user_pool_client.user_pool_client_id,
            description="Cognito User Pool Client ID",
        ).apply_removal_policy(RemovalPolicy.DESTROY)

        # Outputs
        CfnOutput(
            self,
            "WebSocketUrl",
            value=f"ws://{alb.load_balancer_dns_name}/ws",
            description="WebSocket URL for Pipecat bot",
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
            "AlbDns",
            value=alb.load_balancer_dns_name,
            description="Application Load Balancer DNS",
        )
