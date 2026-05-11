"""
Knowledge Base tool for Practice Speaking agent.
Invokes Lambda function to retrieve relevant documents.
"""
import os
import json
import boto3
from strands import tool

lambda_client = boto3.client('lambda')
KB_SEARCH_LAMBDA_ARN = os.getenv("KB_SEARCH_LAMBDA_ARN")


@tool
def search_knowledge_base(query: str) -> str:
    """
    Search the practice speaking knowledge base for relevant information.

    Args:
        query: Search query about language learning, conversation topics, or cultural information

    Returns:
        Relevant text excerpts from the knowledge base
    """
    if not KB_SEARCH_LAMBDA_ARN:
        return json.dumps({"error": "Knowledge base search not configured"})

    try:
        # Invoke Lambda function
        response = lambda_client.invoke(
            FunctionName=KB_SEARCH_LAMBDA_ARN,
            InvocationType='RequestResponse',
            Payload=json.dumps({
                'query': query,
                'numberOfResults': 3
            })
        )

        # Parse Lambda response
        payload = json.loads(response['Payload'].read())
        status_code = payload.get('statusCode', 500)

        if status_code != 200:
            error_body = json.loads(payload.get('body', '{}'))
            return json.dumps({"error": error_body.get('error', 'Unknown error')})

        body = json.loads(payload.get('body', '{}'))
        results = body.get('results', [])

        if not results:
            return "No relevant information found in the knowledge base."

        # Extract text from results
        result_texts = [r['text'] for r in results]
        return '\n\n---\n\n'.join(result_texts)

    except Exception as e:
        return json.dumps({"error": f"Knowledge base search failed: {str(e)}"})
