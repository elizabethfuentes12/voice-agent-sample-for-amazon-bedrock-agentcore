"""
Load story content and metadata from S3.
"""
import boto3
import json
import logging

logger = logging.getLogger(__name__)


def load_story_from_s3(bucket: str, story_title: str, region: str = "us-east-1") -> dict:
    """
    Load story content and metadata from S3.

    Args:
        bucket: S3 bucket name
        story_title: Story title to load
        region: AWS region

    Returns:
        Story metadata with content:
        {
            "title": "The Gift of the Magi",
            "author": "O. Henry",
            "level": "intermediate",
            "content": "Full story text..."
        }
    """
    s3 = boto3.client('s3', region_name=region)

    try:
        # Load metadata.json
        logger.info(f"Loading metadata from s3://{bucket}/metadata.json")
        obj = s3.get_object(Bucket=bucket, Key='metadata.json')
        metadata = json.loads(obj['Body'].read())

        # Find story by title
        story = next(
            (s for s in metadata.get('stories', []) if s.get('title') == story_title),
            None
        )

        if not story:
            logger.warning(f"Story '{story_title}' not found in metadata")
            return None

        # Load story content if file specified
        if 'file' in story:
            logger.info(f"Loading story content from s3://{bucket}/{story['file']}")
            content_obj = s3.get_object(Bucket=bucket, Key=story['file'])
            story['content'] = content_obj['Body'].read().decode('utf-8')
        else:
            logger.warning(f"Story '{story_title}' has no content file")

        return story

    except s3.exceptions.NoSuchKey:
        logger.error(f"metadata.json not found in bucket {bucket}")
        return None
    except Exception as e:
        logger.error(f"Failed to load story: {str(e)}")
        raise
