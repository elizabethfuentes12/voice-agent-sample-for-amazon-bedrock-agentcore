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
from aws_cdk.custom_resources import Provider
from constructs import Construct
import os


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
                    f"arn:aws:s3vectors:{region}:{account}:vector-bucket/{vector_bucket_name}",
                    f"arn:aws:s3vectors:{region}:{account}:vector-bucket/{vector_bucket_name}/*"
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
        vector_creator_lambda = lambda_.Function(
            self,
            "VectorCreator",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="create_s3_vector_handler.lambda_handler",
            code=lambda_.Code.from_asset(os.path.dirname(__file__)),
            role=vector_creator_role,
            timeout=Duration.minutes(5),
        )
        vector_creator_lambda.apply_removal_policy(RemovalPolicy.DESTROY)

        # Custom Resource Provider
        vector_provider = Provider(
            self,
            "VectorProvider",
            on_event_handler=vector_creator_lambda,
        )
        # Note: Provider creates internal Lambda functions that inherit removal policies from child resources

        # Create the vector bucket and index
        create_vector = CustomResource(
            self,
            "CreateVector",
            service_token=vector_provider.service_token,
            properties={
                "VectorBucketName": vector_bucket_name,
                "IndexName": index_name,
                "Dimension": dimension,
                "Region": region,
            },
        )

        # Extract ARNs from Custom Resource
        # Use Token.as_string() with get_att() for attributes
        vector_bucket_arn = Token.as_string(create_vector.get_att("VectorBucketArn"))
        index_arn = Token.as_string(create_vector.get_att("IndexArn"))

        # Bedrock Knowledge Base with S3 Vectors
        self.knowledge_base = bedrock.CfnKnowledgeBase(
            self,
            "KnowledgeBase",
            name="PracticeSpeakingStories",
            description="Stories and lessons for English speaking practice",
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

        # S3 Data Source for Knowledge Base
        self.data_source = bedrock.CfnDataSource(
            self,
            "DataSource",
            knowledge_base_id=self.knowledge_base.attr_knowledge_base_id,
            name="StoriesDataSource",
            description="S3 bucket with stories and lessons",
            data_source_configuration=bedrock.CfnDataSource.DataSourceConfigurationProperty(
                type="S3",
                s3_configuration=bedrock.CfnDataSource.S3DataSourceConfigurationProperty(
                    bucket_arn=self.stories_bucket.bucket_arn,
                ),
            ),
        )
        self.data_source.apply_removal_policy(RemovalPolicy.DESTROY)
        self.data_source.node.add_dependency(self.knowledge_base)

        # Store KB ID in SSM for runtime access
        self.kb_id_param = ssm.StringParameter(
            self,
            "KBIdParam",
            parameter_name="/practice-speaking-v2/knowledge-base/kb-id",
            string_value=self.knowledge_base.attr_knowledge_base_id,
            description="Knowledge Base ID",
        )
        self.kb_id_param.apply_removal_policy(RemovalPolicy.DESTROY)

        # Store stories bucket name in SSM
        self.stories_bucket_param = ssm.StringParameter(
            self,
            "StoriesBucketParam",
            parameter_name="/practice-speaking-v2/knowledge-base/stories-bucket",
            string_value=self.stories_bucket.bucket_name,
            description="S3 bucket for stories",
        )
        self.stories_bucket_param.apply_removal_policy(RemovalPolicy.DESTROY)

        # Store vector bucket name in SSM
        self.vectors_bucket_param = ssm.StringParameter(
            self,
            "VectorsBucketParam",
            parameter_name="/practice-speaking-v2/knowledge-base/vectors-bucket",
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
