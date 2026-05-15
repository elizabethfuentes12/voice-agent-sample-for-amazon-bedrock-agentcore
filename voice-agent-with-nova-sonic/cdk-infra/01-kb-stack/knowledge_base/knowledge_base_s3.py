"""
Bedrock Knowledge Base with S3 Vectors (most economical option).
Uses Custom Resource Lambda to create S3 Vector Bucket and Index.
"""
from aws_cdk import (
    Stack,
    RemovalPolicy,
    Duration,
    CustomResource,
    Token,
    aws_s3 as s3,
    aws_iam as iam,
    aws_lambda as lambda_,
    aws_bedrock as bedrock,
    aws_ssm as ssm,
    CfnOutput,
)
from constructs import Construct
import os
import time


class KnowledgeBaseS3(Construct):
    """Bedrock Knowledge Base using S3 Vectors for economical vector storage."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        stk = Stack.of(self)
        region = stk.region
        account = stk.account

        # S3 bucket for stories (source data)
        self.stories_bucket = s3.Bucket(
            self,
            "StoriesBucket",
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
            versioned=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
        )

        # S3 Vector Bucket and Index created via Custom Resource
        # (not a standard S3 bucket - different API)
        vector_bucket_name = f"practice-speak-vectors-{account}"
        index_name = "stories-index"
        dimension = 1024  # Titan Embeddings V2 dimension

        # IAM role for Knowledge Base
        kb_role = iam.Role(
            self,
            "KnowledgeBaseRole",
            assumed_by=iam.ServicePrincipal("bedrock.amazonaws.com"),
            description="Execution role for Bedrock Knowledge Base with S3 Vectors",
        )

        # Grant S3 read access to stories bucket
        self.stories_bucket.grant_read(kb_role)

        # Grant S3 Vectors permissions to KB role
        kb_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "s3vectors:*"
                ],
                resources=[
                    # Format confirmed from error logs: bucket/name, not vector-bucket/name
                    f"arn:aws:s3vectors:{region}:{account}:bucket/{vector_bucket_name}",
                    f"arn:aws:s3vectors:{region}:{account}:bucket/{vector_bucket_name}/*"
                ],
            )
        )

        # Grant Bedrock model invocation for embeddings
        kb_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeModel"
                ],
                resources=[
                    f"arn:aws:bedrock:{region}::foundation-model/amazon.titan-embed-text-v2:0"
                ],
            )
        )

        # Custom Resource Lambda to create S3 Vector Bucket and Index
        vector_creator_role = iam.Role(
            self,
            "VectorCreatorRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                )
            ],
        )

        # Grant S3 Vectors permissions to Lambda
        vector_creator_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "s3vectors:CreateVectorBucket",
                    "s3vectors:DeleteVectorBucket",
                    "s3vectors:GetVectorBucket",
                    "s3vectors:CreateIndex",
                    "s3vectors:DeleteIndex",
                    "s3vectors:GetIndex"
                ],
                resources=["*"],  # S3 Vectors doesn't support resource-level permissions yet
            )
        )

        # Lambda function for vector bucket/index creation
        lambda_code_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "lambdas",
            "code",
            "vector_creator"
        )

        vector_creator_lambda = lambda_.Function(
            self,
            "VectorCreator",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="lambda_function.lambda_handler",
            code=lambda_.Code.from_asset(lambda_code_path),
            role=vector_creator_role,
            timeout=Duration.minutes(5),
        )
        vector_creator_lambda.apply_removal_policy(RemovalPolicy.DESTROY)

        # Grant CloudFormation permission to invoke the Lambda
        vector_creator_lambda.grant_invoke(iam.ServicePrincipal("cloudformation.amazonaws.com"))

        # Lambda to upload initial stories to S3 bucket
        stories_uploader_role = iam.Role(
            self,
            "StoriesUploaderRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                )
            ],
        )

        # Grant S3 write access to stories bucket
        self.stories_bucket.grant_write(stories_uploader_role)

        lambda_stories_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "lambdas",
            "code",
            "stories_uploader"
        )

        stories_uploader_lambda = lambda_.Function(
            self,
            "StoriesUploader",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="lambda_function.lambda_handler",
            code=lambda_.Code.from_asset(lambda_stories_path),
            role=stories_uploader_role,
            timeout=Duration.minutes(2),
        )
        stories_uploader_lambda.apply_removal_policy(RemovalPolicy.DESTROY)
        stories_uploader_lambda.grant_invoke(iam.ServicePrincipal("cloudformation.amazonaws.com"))

        # Custom Resource to upload stories on stack creation
        upload_stories = CustomResource(
            self,
            "UploadStories",
            service_token=stories_uploader_lambda.function_arn,
            properties={
                "BucketName": self.stories_bucket.bucket_name,
                "Timestamp": str(int(time.time())),  # Force execution on every deploy
            },
        )
        upload_stories.node.add_dependency(self.stories_bucket)

        # Create the vector bucket and index
        # Note: Use Lambda ARN directly as service token (no Provider wrapper to simplify debugging)
        # Note: Include timestamp to force re-execution during development/debugging
        create_vector = CustomResource(
            self,
            "CreateVector",
            service_token=vector_creator_lambda.function_arn,
            properties={
                "VectorBucketName": vector_bucket_name,
                "IndexName": index_name,
                "Dimension": dimension,
                "Region": region,
                "Timestamp": str(int(time.time())),  # Force Lambda execution on every deploy
            },
        )

        # Extract ARNs from Custom Resource
        # Use get_att_string() which wraps Token.as_string(get_att()) for us
        vector_bucket_arn = create_vector.get_att_string("VectorBucketArn")
        index_arn = create_vector.get_att_string("IndexArn")

        # Bedrock Knowledge Base with S3 Vectors
        self.knowledge_base = bedrock.CfnKnowledgeBase(
            self,
            "KnowledgeBase",
            name="PracticeSpeakingStoriesV3",
            description="Stories and lessons for English speaking practice V3",
            role_arn=kb_role.role_arn,
            knowledge_base_configuration=bedrock.CfnKnowledgeBase.KnowledgeBaseConfigurationProperty(
                type="VECTOR",
                vector_knowledge_base_configuration=bedrock.CfnKnowledgeBase.VectorKnowledgeBaseConfigurationProperty(
                    embedding_model_arn=f"arn:aws:bedrock:{region}::foundation-model/amazon.titan-embed-text-v2:0"
                ),
            ),
            storage_configuration=bedrock.CfnKnowledgeBase.StorageConfigurationProperty(
                type="S3_VECTORS",
                s3_vectors_configuration=bedrock.CfnKnowledgeBase.S3VectorsConfigurationProperty(
                    vector_bucket_arn=vector_bucket_arn,
                    index_arn=index_arn,
                ),
            ),
        )
        self.knowledge_base.apply_removal_policy(RemovalPolicy.DESTROY)
        self.knowledge_base.node.add_dependency(kb_role)
        self.knowledge_base.node.add_dependency(create_vector)

        # Ensure KB waits for role's DefaultPolicy to be attached
        # This prevents "unable to assume role" errors due to IAM propagation delay
        kb_role_policy = kb_role.node.try_find_child("DefaultPolicy")
        if kb_role_policy:
            self.knowledge_base.node.add_dependency(kb_role_policy)

        # S3 Data Source for Knowledge Base
        self.data_source = bedrock.CfnDataSource(
            self,
            "DataSource",
            knowledge_base_id=self.knowledge_base.attr_knowledge_base_id,
            name="StoriesDataSourceV3",
            description="S3 bucket with stories and lessons V3",
            data_source_configuration=bedrock.CfnDataSource.DataSourceConfigurationProperty(
                type="S3",
                s3_configuration=bedrock.CfnDataSource.S3DataSourceConfigurationProperty(
                    bucket_arn=self.stories_bucket.bucket_arn,
                ),
            ),
        )
        self.data_source.apply_removal_policy(RemovalPolicy.DESTROY)
        self.data_source.node.add_dependency(self.knowledge_base)

        # Lambda to sync Knowledge Base after stories are uploaded
        kb_sync_role = iam.Role(
            self,
            "KBSyncRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                )
            ],
        )

        # Grant Bedrock Agent permissions for ingestion jobs
        kb_sync_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:StartIngestionJob",
                    "bedrock:ListIngestionJobs",
                ],
                resources=[
                    f"arn:aws:bedrock:{region}:{account}:knowledge-base/*",
                ],
            )
        )

        lambda_sync_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "lambdas",
            "code",
            "kb_sync"
        )

        kb_sync_lambda = lambda_.Function(
            self,
            "KBSync",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="lambda_function.lambda_handler",
            code=lambda_.Code.from_asset(lambda_sync_path),
            role=kb_sync_role,
            timeout=Duration.minutes(3),
        )
        kb_sync_lambda.apply_removal_policy(RemovalPolicy.DESTROY)
        kb_sync_lambda.grant_invoke(iam.ServicePrincipal("cloudformation.amazonaws.com"))

        # Custom Resource to sync KB after stories are uploaded
        sync_kb = CustomResource(
            self,
            "SyncKB",
            service_token=kb_sync_lambda.function_arn,
            properties={
                "KnowledgeBaseId": self.knowledge_base.attr_knowledge_base_id,
                "DataSourceId": self.data_source.attr_data_source_id,
                "Timestamp": str(int(time.time())),  # Force execution
            },
        )
        sync_kb.node.add_dependency(upload_stories)
        sync_kb.node.add_dependency(self.data_source)

        # Store KB ID in SSM for runtime access
        self.kb_id_param = ssm.StringParameter(
            self,
            "KBIdParam",
            parameter_name="/practice-speaking-v3/knowledge-base/kb-id",
            string_value=self.knowledge_base.attr_knowledge_base_id,
            description="Knowledge Base ID",
        )
        self.kb_id_param.apply_removal_policy(RemovalPolicy.DESTROY)

        # Store stories bucket name in SSM
        self.stories_bucket_param = ssm.StringParameter(
            self,
            "StoriesBucketParam",
            parameter_name="/practice-speaking-v3/knowledge-base/stories-bucket",
            string_value=self.stories_bucket.bucket_name,
            description="S3 bucket for stories",
        )
        self.stories_bucket_param.apply_removal_policy(RemovalPolicy.DESTROY)

        # Store vector bucket name in SSM
        self.vectors_bucket_param = ssm.StringParameter(
            self,
            "VectorsBucketParam",
            parameter_name="/practice-speaking-v3/knowledge-base/vectors-bucket",
            string_value=vector_bucket_name,
            description="S3 Vector Bucket name",
        )
        self.vectors_bucket_param.apply_removal_policy(RemovalPolicy.DESTROY)

        # Expose KB ID and ARN
        self.kb_id = self.knowledge_base.attr_knowledge_base_id
        self.kb_arn = self.knowledge_base.attr_knowledge_base_arn

        # Outputs
        CfnOutput(
            scope,
            "StoriesBucketName",
            value=self.stories_bucket.bucket_name,
            description="S3 bucket for uploading stories",
        )

        CfnOutput(
            scope,
            "VectorsBucketName",
            value=vector_bucket_name,
            description="S3 Vector Bucket for embeddings (created via Custom Resource)",
        )

        CfnOutput(
            scope,
            "VectorIndexArn",
            value=index_arn,
            description="S3 Vector Index ARN",
        )

        CfnOutput(
            scope,
            "KnowledgeBaseId",
            value=self.knowledge_base.attr_knowledge_base_id,
            description="Bedrock Knowledge Base ID",
        )
