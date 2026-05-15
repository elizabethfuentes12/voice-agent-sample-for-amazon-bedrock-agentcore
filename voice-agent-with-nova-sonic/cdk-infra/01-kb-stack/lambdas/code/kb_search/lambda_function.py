"""
Lambda function to search Knowledge Base.
Invoked by AgentCore when agent needs to find stories.
"""
import json
import os
import boto3
from botocore.exceptions import ClientError

bedrock_agent = boto3.client('bedrock-agent-runtime')
KB_ID = os.environ['KB_ID']


def lambda_handler(event, context):
    """
    Search Knowledge Base for stories matching query.

    Expected event:
    {
        "query": "search query",
        "numberOfResults": 3  # optional, default 3
    }

    Returns:
    {
        "statusCode": 200,
        "body": JSON string with results
    }
    """
    try:
        query = event.get('query', '')
        num_results = event.get('numberOfResults', 3)

        if not query:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'query parameter is required'})
            }

        # Retrieve from Knowledge Base
        response = bedrock_agent.retrieve(
            knowledgeBaseId=KB_ID,
            retrievalQuery={'text': query},
            retrievalConfiguration={
                'vectorSearchConfiguration': {
                    'numberOfResults': num_results
                }
            }
        )

        # Extract results
        results = []
        for item in response.get('retrievalResults', []):
            results.append({
                'text': item.get('content', {}).get('text', ''),
                'score': item.get('score', 0.0),
                'metadata': item.get('metadata', {})
            })

        return {
            'statusCode': 200,
            'body': json.dumps({
                'results': results,
                'count': len(results)
            })
        }

    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_message = e.response['Error']['Message']
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': f'{error_code}: {error_message}'
            })
        }

    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e)
            })
        }
