"""
Lambda handler for uploading initial stories to S3 bucket.
Custom Resource to populate stories bucket on stack creation.
"""
import json
import boto3
import urllib3
from botocore.exceptions import ClientError
from stories_content import STORIES


def send_response(event, context, response_status, response_data, physical_resource_id=None, reason=None):
    """Send response to CloudFormation."""
    response_url = event.get('ResponseURL')
    if not response_url:
        print("ERROR: No ResponseURL in event")
        return

    response_body = {
        'Status': response_status,
        'Reason': reason or f'See CloudWatch Log Stream: {context.log_stream_name}',
        'PhysicalResourceId': physical_resource_id or context.log_stream_name,
        'StackId': event.get('StackId', 'UNKNOWN'),
        'RequestId': event.get('RequestId', 'UNKNOWN'),
        'LogicalResourceId': event.get('LogicalResourceId', 'UNKNOWN'),
        'Data': response_data
    }

    json_response = json.dumps(response_body)
    headers = {
        'content-type': '',
        'content-length': str(len(json_response))
    }

    try:
        http = urllib3.PoolManager()
        response = http.request('PUT', response_url, headers=headers, body=json_response)
        print(f"CloudFormation response sent successfully (HTTP {response.status})")
    except Exception as e:
        print(f"Failed to send response to CloudFormation: {e}")


def lambda_handler(event, context):
    """CloudFormation Custom Resource handler for uploading stories."""
    print(f"Received event: {json.dumps(event, default=str)}")

    try:
        request_type = event['RequestType']
        props = event.get('ResourceProperties', {})
        bucket_name = props.get('BucketName')

        if request_type == 'Create':
            result = upload_stories(bucket_name)
            send_response(event, context, 'SUCCESS', result, f"stories-uploader-{bucket_name}")

        elif request_type == 'Update':
            # Re-upload stories on update
            result = upload_stories(bucket_name)
            send_response(event, context, 'SUCCESS', result, event.get('PhysicalResourceId'))

        elif request_type == 'Delete':
            # No cleanup needed - S3 bucket has auto-delete enabled
            send_response(event, context, 'SUCCESS', {}, event.get('PhysicalResourceId'))

        else:
            send_response(event, context, 'FAILED', {}, reason=f'Invalid request type: {request_type}')

    except Exception as e:
        error_msg = f"Operation failed: {str(e)}"
        print(error_msg)
        send_response(
            event,
            context,
            'FAILED',
            {},
            physical_resource_id=event.get('PhysicalResourceId', context.log_stream_name),
            reason=error_msg[:1024]
        )


def upload_stories(bucket_name):
    """Upload stories from embedded content to S3 bucket."""
    s3 = boto3.client('s3')

    uploaded = []
    for filename, content in STORIES.items():
        try:
            s3.put_object(
                Bucket=bucket_name,
                Key=filename,
                Body=content.encode('utf-8'),
                ContentType='text/plain'
            )
            uploaded.append(filename)
            print(f"Uploaded: {filename}")
        except ClientError as e:
            print(f"Error uploading {filename}: {e}")
            raise

    return {
        'FilesUploaded': len(uploaded),
        'FileNames': uploaded
    }
