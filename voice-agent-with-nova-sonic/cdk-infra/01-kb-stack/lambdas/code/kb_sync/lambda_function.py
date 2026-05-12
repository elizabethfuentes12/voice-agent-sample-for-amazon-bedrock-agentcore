"""
Lambda handler for syncing Knowledge Base data source.
Custom Resource to trigger ingestion job after stories are uploaded.
"""
import json
import boto3
import urllib3
import time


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
    """CloudFormation Custom Resource handler for KB sync."""
    print(f"Received event: {json.dumps(event, default=str)}")

    try:
        request_type = event['RequestType']
        props = event.get('ResourceProperties', {})
        kb_id = props.get('KnowledgeBaseId')
        data_source_id = props.get('DataSourceId')

        if request_type == 'Create':
            result = sync_knowledge_base(kb_id, data_source_id)
            send_response(event, context, 'SUCCESS', result, f"kb-sync-{kb_id}")

        elif request_type == 'Update':
            # Re-sync on update
            result = sync_knowledge_base(kb_id, data_source_id)
            send_response(event, context, 'SUCCESS', result, event.get('PhysicalResourceId'))

        elif request_type == 'Delete':
            # No cleanup needed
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


def sync_knowledge_base(kb_id, data_source_id):
    """Start ingestion job and wait for completion."""
    bedrock = boto3.client('bedrock-agent')

    # Start ingestion job
    print(f"Starting ingestion job for KB {kb_id}, DataSource {data_source_id}")
    response = bedrock.start_ingestion_job(
        knowledgeBaseId=kb_id,
        dataSourceId=data_source_id
    )

    job_id = response['ingestionJob']['ingestionJobId']
    print(f"Ingestion job started: {job_id}")

    # Wait for job to complete (max 2 minutes)
    max_wait = 120
    start_time = time.time()

    while time.time() - start_time < max_wait:
        jobs = bedrock.list_ingestion_jobs(
            knowledgeBaseId=kb_id,
            dataSourceId=data_source_id,
            maxResults=1
        )

        if jobs['ingestionJobSummaries']:
            job = jobs['ingestionJobSummaries'][0]
            status = job['status']
            print(f"Job status: {status}")

            if status == 'COMPLETE':
                stats = job['statistics']
                return {
                    'JobId': job_id,
                    'Status': status,
                    'DocumentsIndexed': stats['numberOfNewDocumentsIndexed']
                }
            elif status in ['FAILED', 'STOPPED']:
                raise Exception(f"Ingestion job {status}")

        time.sleep(5)

    # Return success even if still in progress
    print("Ingestion job still running, returning success")
    return {
        'JobId': job_id,
        'Status': 'IN_PROGRESS'
    }
