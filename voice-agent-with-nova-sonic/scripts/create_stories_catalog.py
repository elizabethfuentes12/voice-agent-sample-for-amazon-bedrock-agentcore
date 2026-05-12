"""
Create a stories catalog JSON file for frontend browsing.
This catalog includes metadata for all stories (title, author, level, reading time)
without the full content, so the frontend can display a browsable list.
"""
import json
from pathlib import Path
from typing import List, Dict


def create_catalog() -> List[Dict]:
    """
    Create catalog from story metadata JSON files.
    """
    stories_dir = Path(__file__).parent.parent / "stories"
    catalog = []

    # Read all JSON metadata files
    for json_file in sorted(stories_dir.glob("*.json")):
        with open(json_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)

            # Add filename for S3 key reference
            txt_file = json_file.with_suffix('.txt')
            metadata['filename'] = txt_file.name
            metadata['s3_key'] = f"stories/{txt_file.name}"

            catalog.append(metadata)

    return catalog


def save_catalog(catalog: List[Dict]):
    """
    Save catalog as JSON file for frontend consumption.
    """
    output_file = Path(__file__).parent.parent / "stories" / "catalog.json"

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            'version': '1.0',
            'total_stories': len(catalog),
            'levels': ['beginner', 'intermediate', 'advanced'],
            'sources': ['American Literature', 'Project Gutenberg'],
            'stories': catalog
        }, f, indent=2)

    print(f"✅ Catalog created: {output_file}")
    print(f"   Total stories: {len(catalog)}")

    # Print breakdown by level
    levels = {}
    for story in catalog:
        level = story.get('level', 'unknown')
        levels[level] = levels.get(level, 0) + 1

    print("\n📊 Stories by level:")
    for level, count in sorted(levels.items()):
        print(f"   {level}: {count}")


def create_upload_catalog_script():
    """
    Create bash script to upload catalog to S3 (public read for frontend).
    """
    upload_script = Path(__file__).parent / "upload_catalog.sh"

    with open(upload_script, 'w') as f:
        f.write("""#!/bin/bash
# Upload stories catalog to S3 for frontend browsing

set -e

# Get bucket name from SSM
BUCKET=$(aws ssm get-parameter --name /practice-speaking/knowledge-base/bucket-name --query 'Parameter.Value' --output text)

echo "Uploading catalog to S3 bucket: $BUCKET"

# Upload catalog.json (with public-read ACL for frontend access)
aws s3 cp ../stories/catalog.json s3://$BUCKET/catalog.json --content-type "application/json"

echo "✅ Catalog uploaded: s3://$BUCKET/catalog.json"
echo ""
echo "Frontend can fetch catalog from:"
echo "https://$BUCKET.s3.amazonaws.com/catalog.json"
""")

    upload_script.chmod(0o755)
    print(f"\n📝 Upload script created: {upload_script}")


def main():
    print("Creating stories catalog...\n")

    catalog = create_catalog()
    save_catalog(catalog)
    create_upload_catalog_script()

    print("\n✅ Done!")
    print("\nNext steps:")
    print("1. Run: ./scripts/upload_catalog.sh")
    print("2. Frontend fetches catalog from S3")
    print("3. User selects story → frontend passes story content to WebSocket")


if __name__ == "__main__":
    main()
