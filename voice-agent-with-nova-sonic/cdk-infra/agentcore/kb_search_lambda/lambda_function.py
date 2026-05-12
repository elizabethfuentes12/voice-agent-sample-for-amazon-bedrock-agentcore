"""
Lambda function to search Knowledge Base.
Invoked by AgentCore Runtime tool.
"""
import json
import os
import boto3
from botocore.exceptions import ClientError

bedrock_agent_runtime = boto3.client('bedrock-agent-runtime')
KNOWLEDGE_BASE_ID = os.environ.get('KNOWLEDGE_BASE_ID')


def lambda_handler(event, context):
    """
    Search Knowledge Base and return results.

    Expected event:
    {
        "query": "search query text",
        "numberOfResults": 3  # optional, defaults to 3
    }
    """
    try:
        query = event.get('query')
        if not query:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'Missing query parameter'})
            }

        if not KNOWLEDGE_BASE_ID:
            return {
                'statusCode': 500,
                'body': json.dumps({'error': 'Knowledge base not configured'})
            }

        num_results = event.get('numberOfResults', 3)

        response = bedrock_agent_runtime.retrieve(
            knowledgeBaseId=KNOWLEDGE_BASE_ID,
            retrievalConfiguration={
                'vectorSearchConfiguration': {
                    'numberOfResults': num_results,
                    'overrideSearchType': 'SEMANTIC'
                }
            },
            retrievalQuery={'text': query}
        )

        if not response.get('retrievalResults'):
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'results': [],
                    'message': 'No relevant information found'
                })
            }

        # Extract text from results
        results = []
        for r in response['retrievalResults'][:num_results]:
            results.append({
                'text': r['content']['text'],
                'score': r['score']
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
                'error': f'AWS Error: {error_code}',
                'message': error_message
            })
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'Internal error',
                'message': str(e)
            })
        }
