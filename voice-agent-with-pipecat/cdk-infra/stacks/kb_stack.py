"""
Knowledge Base Stack - Creates KB with S3 Vectors, saves KB ID to SSM.
This stack runs FIRST and exports KB ID for the AgentCore stack.
"""
from aws_cdk import Stack, CfnOutput, aws_ssm as ssm
from constructs import Construct
from knowledge_bases.knowledge_base_s3 import KnowledgeBaseS3


class KnowledgeBaseStack(Stack):
    """
    Stack 1: Knowledge Base with S3 Vectors.
    Exports KB ID via SSM Parameter Store for AgentCore stack to consume.
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create Knowledge Base with S3 Vectors
        kb = KnowledgeBaseS3(self, "KB")

        # Export KB ID to SSM for AgentCore stack to read
        # NOTE: KnowledgeBaseS3 construct already creates:
        # - SSM Parameter: /practice-speaking/knowledge-base/kb-id
        # - CfnOutputs: KnowledgeBaseId, StoriesBucketName, VectorsBucketName, VectorIndexArn
        # No need to duplicate outputs here
