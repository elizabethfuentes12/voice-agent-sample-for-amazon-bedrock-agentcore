"""
DynamoDB Tables Construct for Practice Speaking.
Manages session tracking for WebSocket connections.
"""
from aws_cdk import RemovalPolicy, aws_dynamodb as ddb
from constructs import Construct

TABLE_CONFIG = dict(
    removal_policy=RemovalPolicy.DESTROY,
    billing_mode=ddb.BillingMode.PAY_PER_REQUEST,
    point_in_time_recovery=True,  # Boolean value for CDK Table construct
    encryption=ddb.TableEncryption.AWS_MANAGED,
)


class SessionTables(Construct):
    """DynamoDB tables for session management."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # WebSocket connection sessions table
        self.sessions = ddb.Table(
            self,
            "SessionsTable",
            partition_key=ddb.Attribute(
                name="connectionId", type=ddb.AttributeType.STRING
            ),
            sort_key=ddb.Attribute(
                name="sessionId", type=ddb.AttributeType.STRING
            ),
            time_to_live_attribute="ttl",
            **TABLE_CONFIG,
        )

        # Add GSI for querying by sessionId
        self.sessions.add_global_secondary_index(
            index_name="SessionIdIndex",
            partition_key=ddb.Attribute(
                name="sessionId", type=ddb.AttributeType.STRING
            ),
            projection_type=ddb.ProjectionType.ALL,
        )
