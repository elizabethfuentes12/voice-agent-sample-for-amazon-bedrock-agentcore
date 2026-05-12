"""
AgentCore Runtime Deployment Construct.
Builds deployment package and creates CfnRuntime following user's pattern.
"""
import os
import subprocess
from aws_cdk import (
    Stack,
    RemovalPolicy,
    aws_bedrockagentcore as bedrockagentcore,
    aws_iam as iam,
    aws_s3_assets as s3_assets,
    aws_ssm as ssm,
)
from constructs import Construct


class AgentCoreDeployment(Construct):
    """AgentCore Runtime deployment with code packaging."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        role: iam.IRole,
        memory_id: str,
        facts_strategy_id: str,
        preferences_strategy_id: str,
        kb_id: str = None,  # Optional
        model_id: str = None,  # Optional - defaults in agent code if not provided
        kb_search_lambda_arn: str = None,  # Optional - Lambda ARN for KB search
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        stk = Stack.of(self)
        region = stk.region

        # Build deployment package (ARM64 for Lambda compatibility)
        agent_code_dir = os.path.join(
            os.path.dirname(__file__), "agent_code"
        )

        package_script = os.path.join(
            os.path.dirname(__file__), "scripts", "create_deployment_package.sh"
        )

        # Run build script to create deployment package
        try:
            result = subprocess.run(
                ["bash", package_script, agent_code_dir],
                check=True,
                capture_output=True,
                text=True,
            )
            print(f"✓ Deployment package created: {result.stdout}")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to create deployment package:")
            print(f"   stdout: {e.stdout}")
            print(f"   stderr: {e.stderr}")
            raise

        # Upload deployment package as S3 asset
        code_asset = s3_assets.Asset(
            self,
            "AgentCode",
            path=os.path.join(agent_code_dir, "deployment_package.zip"),
        )

        # Grant read access to the role
        code_asset.grant_read(role)

        # Environment variables for the agent (all from constructor parameters)
        env_vars = {
            "BEDROCK_AGENTCORE_MEMORY_ID": memory_id,
            "FACTS_STRATEGY_ID": facts_strategy_id,
            "PREFERENCES_STRATEGY_ID": preferences_strategy_id,
            "AWS_REGION": region,
        }

        # Add optional environment variables only if provided
        if kb_id:
            env_vars["KNOWLEDGE_BASE_ID"] = kb_id
        if model_id:
            env_vars["MODEL_ID"] = model_id
        if kb_search_lambda_arn:
            env_vars["KB_SEARCH_LAMBDA_ARN"] = kb_search_lambda_arn

        # Create AgentCore Runtime using CfnRuntime
        self.runtime = bedrockagentcore.CfnRuntime(
            self,
            "Runtime",
            agent_runtime_name="PracticeSpeakingAgent",
            description="Practice Speaking agent with Nova Sonic S2S, Memory, and tools",
            agent_runtime_artifact=bedrockagentcore.CfnRuntime.AgentRuntimeArtifactProperty(
                code_configuration=bedrockagentcore.CfnRuntime.CodeConfigurationProperty(
                    code=bedrockagentcore.CfnRuntime.CodeProperty(
                        s3=bedrockagentcore.CfnRuntime.S3LocationProperty(
                            bucket=code_asset.s3_bucket_name,
                            prefix=code_asset.s3_object_key,
                        )
                    ),
                    entry_point=["practice_speaking_agent.py"],
                    runtime="PYTHON_3_11",
                )
            ),
            network_configuration=bedrockagentcore.CfnRuntime.NetworkConfigurationProperty(
                network_mode="PUBLIC"
            ),
            lifecycle_configuration=bedrockagentcore.CfnRuntime.LifecycleConfigurationProperty(
                idle_runtime_session_timeout=900,  # 15 minutes
                max_lifetime=28800,  # 8 hours
            ),
            role_arn=role.role_arn,
            environment_variables=env_vars,
        )
        self.runtime.apply_removal_policy(RemovalPolicy.DESTROY)
        self.runtime.node.add_dependency(code_asset)

        # Store Runtime ARN in SSM for Lambda invocation
        self.runtime_arn_param = ssm.StringParameter(
            self,
            "RuntimeArnParam",
            parameter_name="/practice-speaking-v2/agentcore/runtime-arn",
            string_value=self.runtime.attr_agent_runtime_arn,
            description="AgentCore Runtime ARN for Lambda invocation",
        )
        self.runtime_arn_param.apply_removal_policy(RemovalPolicy.DESTROY)

        # Expose runtime ARN
        self.runtime_arn = self.runtime.attr_agent_runtime_arn
