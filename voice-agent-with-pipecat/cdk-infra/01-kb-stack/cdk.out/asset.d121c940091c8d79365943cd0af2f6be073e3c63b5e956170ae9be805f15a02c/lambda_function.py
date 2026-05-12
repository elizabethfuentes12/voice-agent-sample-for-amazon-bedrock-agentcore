"""
Lambda handler for creating S3 Vector Bucket and Index.
Custom Resource to create vector bucket and index for Bedrock KB.
Includes robust error handling to prevent CloudFormation from hanging.
"""
import json
import boto3
import traceback
from botocore.exceptions import ClientError


def send_response(event, context, response_status, response_data, physical_resource_id=None, reason=None):
    """
    Send response to CloudFormation to prevent hanging.
    CRITICAL: Always call this function before returning from handler.
    """
    import urllib3

    # Validate that ResponseURL exists
    response_url = event.get('ResponseURL')
    if not response_url:
        print("ERROR: No ResponseURL in event - cannot notify CloudFormation")
        return

    response_body = {
        'Status': response_status,
        'Reason': reason or f'See CloudWatch Log Stream: {context.log_stream_name}',
        'PhysicalResourceId': physical_resource_id or context.aws_request_id,
        'StackId': event.get('StackId', 'UNKNOWN'),
        'RequestId': event.get('RequestId', 'UNKNOWN'),
        'LogicalResourceId': event.get('LogicalResourceId', 'UNKNOWN'),
        'Data': response_data
    }

    json_response = json.dumps(response_body)

    # Debug: log the response being sent to CloudFormation
    print(f"Sending response to CloudFormation: {json_response}")

    headers = {
        'content-type': '',
        'content-length': str(len(json_response))
    }

    try:
        http = urllib3.PoolManager()
        response = http.request('PUT', response_url, headers=headers, body=json_response)
        print(f"CloudFormation response sent successfully (HTTP {response.status})")
    except Exception as e:
        print(f"CRITICAL: Failed to send response to CloudFormation: {e}")
        # Still print the full response body for debugging
        print(f"Response body was: {json_response}")


def lambda_handler(event, context):
    """
    CloudFormation Custom Resource handler.
    Creates S3 Vector Bucket and Index for Bedrock Knowledge Base.

    IMPORTANT: This function MUST always send a response to CloudFormation,
    even in catastrophic failure scenarios, to prevent stack from hanging.
    """
    # First line: log the raw event for debugging
    print(f"Received event: {json.dumps(event, default=str)}")

    # Outer try/catch to handle catastrophic failures
    try:
        # Validate required fields exist
        if 'RequestType' not in event:
            send_response(event, context, 'FAILED', {}, reason='Missing RequestType in event')
            return

        request_type = event['RequestType']
        props = event.get('ResourceProperties', {})

        # Inner try/catch for operation-specific errors
        try:
            if request_type == 'Create':
                result = on_create(event, context)
                print(f"Create operation result: {json.dumps(result, default=str)}")
                # Separate PhysicalResourceId from Data attributes
                physical_id = result.pop('PhysicalResourceId')
                send_response(event, context, 'SUCCESS', result, physical_id)

            elif request_type == 'Update':
                result = on_update(event, context)
                physical_id = result.pop('PhysicalResourceId')
                send_response(event, context, 'SUCCESS', result, physical_id)

            elif request_type == 'Delete':
                result = on_delete(event, context)
                send_response(event, context, 'SUCCESS', result, event.get('PhysicalResourceId', context.aws_request_id))

            else:
                send_response(event, context, 'FAILED', {}, reason=f'Invalid request type: {request_type}')

        except Exception as e:
            error_msg = f"Operation failed: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            # Always notify CloudFormation of failure
            send_response(
                event,
                context,
                'FAILED',
                {},
                physical_resource_id=event.get('PhysicalResourceId', context.aws_request_id),
                reason=error_msg[:1024]  # CloudFormation reason max 1024 chars
            )

    except Exception as e:
        # Catastrophic failure - last resort
        error_msg = f"CATASTROPHIC ERROR: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        try:
            send_response(
                event,
                context,
                'FAILED',
                {},
                physical_resource_id=getattr(context, 'aws_request_id', 'UNKNOWN'),
                reason=error_msg[:1024]
            )
        except Exception as send_error:
            print(f"Failed to send error response: {send_error}")
            # Nothing more we can do - log and exit
            print("CloudFormation stack will timeout after 1 hour")


def on_create(event, context):
    """Create the S3 Vector Bucket and Index."""
    props = event['ResourceProperties']
    bucket_name = props['VectorBucketName']
    index_name = props['IndexName']
    dimension = int(props['Dimension'])
    region = props['Region']

    print(f"Creating vector bucket '{bucket_name}' and index '{index_name}' with dimension {dimension}")

    s3vectors = boto3.client('s3vectors', region_name=region)

    # Step 1: Create Vector Bucket
    try:
        response = s3vectors.create_vector_bucket(
            vectorBucketName=bucket_name
        )
        print(f"DEBUG: create_vector_bucket response: {json.dumps(response, default=str)}")
        # Handle both nested and flat response structures
        bucket_arn = response.get('vectorBucket', {}).get('vectorBucketArn') or response.get('vectorBucketArn')
        print(f"Vector bucket created: {bucket_arn}")
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code in ['BucketAlreadyOwnedByYou', 'ConflictException', 'ResourceAlreadyExistsException']:
            print(f"Vector bucket '{bucket_name}' already exists (error: {error_code}), getting ARN")
            response = s3vectors.get_vector_bucket(vectorBucketName=bucket_name)
            bucket_arn = response['vectorBucket']['vectorBucketArn']
        else:
            raise

    # Step 2: Create Vector Index
    try:
        response = s3vectors.create_index(
            vectorBucketName=bucket_name,
            indexName=index_name,
            dataType='float32',
            dimension=dimension,
            distanceMetric='euclidean',
            metadataConfiguration={
                'nonFilterableMetadataKeys': [
                    'AMAZON_BEDROCK_TEXT_CHUNK',
                    'AMAZON_BEDROCK_METADATA'
                ]
            }
        )
        print(f"DEBUG: create_index response: {json.dumps(response, default=str)}")
        # Handle both nested and flat response structures
        index_arn = response.get('index', {}).get('indexArn') or response.get('indexArn')
        print(f"Vector index created: {index_arn}")
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceAlreadyExistsException':
            print(f"Vector index '{index_name}' already exists, getting ARN")
            response = s3vectors.get_index(
                vectorBucketName=bucket_name,
                indexName=index_name
            )
            # Check if response is nested (like get_vector_bucket)
            index_arn = response.get('index', {}).get('indexArn') or response.get('indexArn')
        else:
            raise

    physical_id = f"{bucket_name}/{index_name}"

    # Validate that we got the ARNs
    if not bucket_arn:
        raise ValueError(f"Failed to extract bucket_arn from S3 Vectors response")
    if not index_arn:
        raise ValueError(f"Failed to extract index_arn from S3 Vectors response")

    return {
        'PhysicalResourceId': physical_id,
        'VectorBucketArn': bucket_arn,
        'IndexArn': index_arn,
        'VectorBucketName': bucket_name,
        'IndexName': index_name
    }


def on_update(event, context):
    """
    Update is a no-op - vector bucket and index can't be modified.
    Return existing physical resource ID.
    """
    physical_id = event.get('PhysicalResourceId', context.aws_request_id)
    props = event['ResourceProperties']

    # Extract bucket/index from physical ID
    parts = physical_id.split('/')
    bucket_name = parts[0] if len(parts) > 0 else props['VectorBucketName']
    index_name = parts[1] if len(parts) > 1 else props['IndexName']
    region = props['Region']

    print(f"Update request for vector bucket '{bucket_name}' and index '{index_name}'")

    s3vectors = boto3.client('s3vectors', region_name=region)

    # Get current ARNs (handle case where resources don't exist)
    try:
        bucket_response = s3vectors.get_vector_bucket(vectorBucketName=bucket_name)
        bucket_arn = bucket_response['vectorBucket']['vectorBucketArn']
    except ClientError as e:
        if e.response['Error']['Code'] in ['NoSuchBucket', 'ResourceNotFoundException']:
            print(f"Vector bucket '{bucket_name}' not found - will create on update")
            # Recreate the resource
            return on_create(event, context)
        else:
            raise

    try:
        index_response = s3vectors.get_index(vectorBucketName=bucket_name, indexName=index_name)
        index_arn = index_response.get('index', {}).get('indexArn') or index_response.get('indexArn')
    except ClientError as e:
        if e.response['Error']['Code'] in ['NoSuchKey', 'ResourceNotFoundException']:
            print(f"Vector index '{index_name}' not found - will create on update")
            # Recreate the resource
            return on_create(event, context)
        else:
            raise

    print("Update complete - resources already exist")
    return {
        'PhysicalResourceId': physical_id,
        'VectorBucketArn': bucket_arn,
        'IndexArn': index_arn,
        'VectorBucketName': bucket_name,
        'IndexName': index_name
    }


def on_delete(event, context):
    """
    Delete the S3 Vector Index and Bucket.
    NOTE: Index must be deleted before bucket.
    """
    physical_id = event.get('PhysicalResourceId', context.aws_request_id)

    # If physical ID is just the request ID, resource was never created
    if physical_id == context.aws_request_id or '/' not in physical_id:
        print("Resource was never created or physical ID invalid, skipping delete")
        return {'PhysicalResourceId': physical_id}

    parts = physical_id.split('/')
    bucket_name = parts[0]
    index_name = parts[1]

    props = event['ResourceProperties']
    region = props['Region']

    print(f"Deleting vector index '{index_name}' and bucket '{bucket_name}'")

    s3vectors = boto3.client('s3vectors', region_name=region)

    # Step 1: Delete Vector Index
    try:
        s3vectors.delete_index(
            vectorBucketName=bucket_name,
            indexName=index_name
        )
        print(f"Vector index '{index_name}' deleted")
    except ClientError as e:
        if e.response['Error']['Code'] in ['NoSuchKey', 'ResourceNotFoundException']:
            print(f"Vector index '{index_name}' does not exist, skipping")
        else:
            print(f"Error deleting index (non-fatal): {e}")
            # Don't fail deletion if index delete fails

    # Step 2: Delete Vector Bucket
    try:
        s3vectors.delete_vector_bucket(
            vectorBucketName=bucket_name
        )
        print(f"Vector bucket '{bucket_name}' deleted")
    except ClientError as e:
        if e.response['Error']['Code'] in ['NoSuchBucket', 'ResourceNotFoundException']:
            print(f"Vector bucket '{bucket_name}' does not exist, skipping")
        elif e.response['Error']['Code'] == 'BucketNotEmpty':
            print(f"Vector bucket '{bucket_name}' not empty, leaving for manual cleanup")
        else:
            print(f"Error deleting bucket (non-fatal): {e}")
            # Don't fail deletion if bucket delete fails

    return {'PhysicalResourceId': physical_id}
# Updated Sun May 10 09:21:57 PDT 2026
# Fixed nested response structure Sun May 10 10:03:26 PDT 2026
# Fixed create_index response handling Sun May 10 10:15:00 PDT 2026
# Fixed Data vs PhysicalResourceId separation Sun May 10 10:20:00 PDT 2026
# Fixed create_vector_bucket nested response Sun May 10 10:35:00 PDT 2026
# Added response validation and debug logging Sun May 10 10:40:00 PDT 2026
# Added DEBUG print statements for API responses Sun May 10 13:22:00 PDT 2026
