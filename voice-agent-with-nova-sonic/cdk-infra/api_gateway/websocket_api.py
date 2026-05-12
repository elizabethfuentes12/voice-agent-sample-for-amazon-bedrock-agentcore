"""
API Gateway WebSocket API for Nova Sonic audio streaming.

Based on the workshop example, this WebSocket API forwards events
from the frontend to Lambda, which manages Nova Sonic streaming.
"""
from aws_cdk import (
    aws_apigatewayv2 as apigwv2,
    aws_lambda as lambda_,
    aws_iam as iam,
    Stack,
)
from constructs import Construct


class WebSocketApi(Construct):
    """WebSocket API for real-time audio streaming."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        s2s_handler: lambda_.Function,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # WebSocket API
        self.api = apigwv2.CfnApi(
            self,
            "Api",
            name="PracticeSpeakingWebSocket",
            protocol_type="WEBSOCKET",
            route_selection_expression="$request.body.action",
            description="WebSocket API for Nova Sonic audio streaming",
        )

        # Lambda integration
        integration = apigwv2.CfnIntegration(
            self,
            "Integration",
            api_id=self.api.ref,
            integration_type="AWS_PROXY",
            integration_uri=f"arn:aws:apigateway:{Stack.of(self).region}:lambda:path/2015-03-31/functions/{s2s_handler.function_arn}/invocations",
        )

        # $connect route
        connect_route = apigwv2.CfnRoute(
            self,
            "ConnectRoute",
            api_id=self.api.ref,
            route_key="$connect",
            target=f"integrations/{integration.ref}",
        )

        # $disconnect route
        disconnect_route = apigwv2.CfnRoute(
            self,
            "DisconnectRoute",
            api_id=self.api.ref,
            route_key="$disconnect",
            target=f"integrations/{integration.ref}",
        )

        # $default route (handles all other messages)
        default_route = apigwv2.CfnRoute(
            self,
            "DefaultRoute",
            api_id=self.api.ref,
            route_key="$default",
            target=f"integrations/{integration.ref}",
        )

        # Stage
        stage = apigwv2.CfnStage(
            self,
            "Stage",
            api_id=self.api.ref,
            stage_name="prod",
            auto_deploy=True,
            default_route_settings=apigwv2.CfnStage.RouteSettingsProperty(
                throttling_burst_limit=500,
                throttling_rate_limit=1000,
            ),
        )

        # Grant Lambda permission to be invoked by API Gateway
        s2s_handler.add_permission(
            "ApiGatewayInvoke",
            principal=iam.ServicePrincipal("apigateway.amazonaws.com"),
            source_arn=f"arn:aws:execute-api:{Stack.of(self).region}:{Stack.of(self).account}:{self.api.ref}/*",
        )

        # WebSocket URL
        self.url = f"wss://{self.api.ref}.execute-api.{Stack.of(self).region}.amazonaws.com/{stage.stage_name}"
