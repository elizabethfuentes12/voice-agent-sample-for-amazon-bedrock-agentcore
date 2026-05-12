"""
SSM Parameter Store helper for cross-stack communication.
Reads SSM parameters at synthesis time using boto3 (not CDK constructs).
"""
import boto3
import os


def get_ssm_parameter(parameter_name: str, region: str = None) -> str:
    """
    Read SSM Parameter Store value at synthesis time.
    Used to pass values from Stack 1 (KB) to Stack 2 (AgentCore).

    Args:
        parameter_name: SSM parameter path (e.g., "/practice-speaking/knowledge-base/kb-id")
        region: AWS region (defaults to AWS_REGION env var or us-east-1)

    Returns:
        Parameter value as string

    Raises:
        Exception if parameter doesn't exist
    """
    if region is None:
        region = os.environ.get("AWS_REGION", "us-east-1")

    ssm_client = boto3.client("ssm", region_name=region)

    try:
        response = ssm_client.get_parameter(Name=parameter_name)
        value = response["Parameter"]["Value"]
        print(f"✓ Read SSM parameter: {parameter_name} = {value}")
        return value
    except ssm_client.exceptions.ParameterNotFound:
        raise Exception(
            f"SSM Parameter '{parameter_name}' not found. "
            f"Make sure to deploy the Knowledge Base stack first."
        )
    except Exception as e:
        raise Exception(f"Error reading SSM parameter '{parameter_name}': {e}")
