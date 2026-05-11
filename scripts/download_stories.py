"""
Download ~100 English learning stories from American Literature and Project Gutenberg.
Stories are saved as individual text files with metadata JSON for the Knowledge Base.
"""
import requests
from bs4 import BeautifulSoup
import json
import time
from pathlib import Path
from typing import List, Dict
import re


# Output directory
STORIES_DIR = Path(__file__).parent.parent / "stories"
STORIES_DIR.mkdir(exist_ok=True)


def clean_text(text: str) -> str:
    """Clean and normalize text."""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove special characters but keep punctuation
    text = re.sub(r'[^\w\s.,!?;:\'"()-]', '', text)
    return text.strip()


def estimate_reading_time(text: str) -> int:
    """Estimate reading time in minutes (avg 200 words/min)."""
    word_count = len(text.split())
    return max(1, word_count // 200)


def download_american_literature_stories() -> List[Dict]:
    """
    Download stories from American Literature.
    Categories: Short Stories, Children's Stories, Fairy Tales
    """
    stories = []

    # Short story library (O. Henry, Edgar Allan Poe, Kate Chopin, etc.)
    base_urls = [
        "https://americanliterature.com/short-story-library",
        "https://americanliterature.com/childrens-stories",
        "https://americanliterature.com/fairy-tales"
    ]

    for base_url in base_urls:
        try:
            print(f"Fetching stories from {base_url}...")
            response = requests.get(base_url, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')

            # Find story links (adjust selector based on site structure)
            story_links = soup.find_all('a', href=True)

            for link in story_links[:40]:  # ~40 stories per category
                href = link.get('href')
                if not href or 'short-story-library' not in href and 'author' in href:
                    continue

                story_url = href if href.startswith('http') else f"https://americanliterature.com{href}"
                story_title = link.get_text(strip=True)

                if not story_title or len(story_title) < 3:
                    continue

                print(f"  Downloading: {story_title}")

                try:
                    story_response = requests.get(story_url, timeout=10)
                    story_soup = BeautifulSoup(story_response.content, 'html.parser')

                    # Extract story content (adjust selector)
                    content_div = story_soup.find('div', class_='story-text') or story_soup.find('article')
                    if not content_div:
                        continue

                    story_text = content_div.get_text(separator='\n', strip=True)
                    story_text = clean_text(story_text)

                    if len(story_text) < 500:  # Skip very short texts
                        continue

                    # Extract author if available
                    author = "Unknown"
                    author_tag = story_soup.find('span', class_='author') or story_soup.find('a', href=re.compile('author'))
                    if author_tag:
                        author = author_tag.get_text(strip=True)

                    reading_time = estimate_reading_time(story_text)

                    stories.append({
                        'title': story_title,
                        'author': author,
                        'source': 'American Literature',
                        'url': story_url,
                        'content': story_text,
                        'reading_time_minutes': reading_time,
                        'word_count': len(story_text.split())
                    })

                    time.sleep(1)  # Be respectful to the server

                except Exception as e:
                    print(f"    Error downloading {story_title}: {e}")
                    continue

        except Exception as e:
            print(f"Error fetching {base_url}: {e}")
            continue

    return stories


def download_project_gutenberg_stories() -> List[Dict]:
    """
    Download popular classics from Project Gutenberg.
    These are full books but great for advanced learners.
    """
    stories = []

    # Popular books for English learners (ID: book_id)
    books = [
        (11, "Alice's Adventures in Wonderland", "Lewis Carroll"),
        (1342, "Pride and Prejudice", "Jane Austen"),
        (2641, "A Room with a View", "E. M. Forster"),
        (76, "Adventures of Huckleberry Finn", "Mark Twain"),
        (1661, "The Adventures of Sherlock Holmes", "Arthur Conan Doyle"),
        (145, "Middlemarch", "George Eliot"),
        (98, "A Tale of Two Cities", "Charles Dickens"),
        (1260, "Jane Eyre", "Charlotte Brontë"),
        (174, "The Picture of Dorian Gray", "Oscar Wilde"),
        (1952, "The Yellow Wallpaper", "Charlotte Perkins Gilman"),
    ]

    for book_id, title, author in books:
        try:
            print(f"Downloading: {title} by {author}")
            url = f"https://www.gutenberg.org/files/{book_id}/{book_id}-0.txt"

            response = requests.get(url, timeout=30)
            text = response.text

            # Remove Project Gutenberg header/footer
            start_marker = "*** START OF"
            end_marker = "*** END OF"

            start_idx = text.find(start_marker)
            end_idx = text.find(end_marker)

            if start_idx != -1:
                text = text[start_idx:]
                text = text[text.find('\n')+1:]  # Skip the marker line

            if end_idx != -1:
                text = text[:end_idx]

            text = clean_text(text)

            if len(text) < 1000:
                continue

            reading_time = estimate_reading_time(text)

            stories.append({
                'title': title,
                'author': author,
                'source': 'Project Gutenberg',
                'url': f"https://www.gutenberg.org/ebooks/{book_id}",
                'content': text,
                'reading_time_minutes': reading_time,
                'word_count': len(text.split())
            })

            time.sleep(2)

        except Exception as e:
            print(f"  Error downloading {title}: {e}")
            continue

    return stories


def save_stories(stories: List[Dict]):
    """Save stories as individual text files with metadata JSON."""
    for i, story in enumerate(stories, 1):
        # Create safe filename
        safe_title = re.sub(r'[^\w\s-]', '', story['title'])
        safe_title = re.sub(r'[-\s]+', '-', safe_title)
        filename = f"{i:03d}_{safe_title[:50]}.txt"

        filepath = STORIES_DIR / filename

        # Write story content
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"Title: {story['title']}\n")
            f.write(f"Author: {story['author']}\n")
            f.write(f"Reading Time: ~{story['reading_time_minutes']} minutes\n")
            f.write(f"Word Count: {story['word_count']}\n")
            f.write(f"Source: {story['source']}\n\n")
            f.write("=" * 80 + "\n\n")
            f.write(story['content'])

        # Write metadata JSON
        metadata_file = filepath.with_suffix('.json')
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump({
                'title': story['title'],
                'author': story['author'],
                'source': story['source'],
                'url': story['url'],
                'reading_time_minutes': story['reading_time_minutes'],
                'word_count': story['word_count'],
                'level': 'beginner' if story['word_count'] < 1000 else 'intermediate' if story['word_count'] < 5000 else 'advanced'
            }, f, indent=2)

        print(f"Saved: {filename}")


def main():
    print("Downloading English learning stories...\n")

    all_stories = []

    # Download from American Literature
    print("=" * 80)
    print("AMERICAN LITERATURE")
    print("=" * 80)
    american_stories = download_american_literature_stories()
    all_stories.extend(american_stories)
    print(f"\nDownloaded {len(american_stories)} stories from American Literature\n")

    # Download from Project Gutenberg
    print("=" * 80)
    print("PROJECT GUTENBERG")
    print("=" * 80)
    project_gutenberg_stories = download_project_gutenberg_stories()
    all_stories.extend(project_gutenberg_stories)
    print(f"\nDownloaded {len(project_gutenberg_stories)} stories from Project Gutenberg\n")

    # Save all stories
    print("=" * 80)
    print("SAVING STORIES")
    print("=" * 80)
    save_stories(all_stories)

    print(f"\n✅ Total stories downloaded: {len(all_stories)}")
    print(f"📁 Saved to: {STORIES_DIR}")

    # Create upload script
    create_upload_script(len(all_stories))


def create_upload_script(story_count: int):
    """Create a bash script to upload stories to S3."""
    upload_script = STORIES_DIR.parent / "scripts" / "upload_stories.sh"

    with open(upload_script, 'w') as f:
        f.write("""#!/bin/bash
# Upload stories to S3 Knowledge Base bucket

set -e

# Get bucket name from SSM
BUCKET=$(aws ssm get-parameter --name /practice-speaking/knowledge-base/bucket-name --query 'Parameter.Value' --output text)

echo "Uploading stories to S3 bucket: $BUCKET"

# Upload all .txt files
aws s3 sync ../stories/ s3://$BUCKET/stories/ --exclude "*.json" --include "*.txt"

echo "✅ Stories uploaded successfully"

# Get Knowledge Base ID
KB_ID=$(aws ssm get-parameter --name /practice-speaking/knowledge-base/kb-id --query 'Parameter.Value' --output text)

# Get Data Source ID
DATA_SOURCE_ID=$(aws bedrock-agent list-data-sources --knowledge-base-id $KB_ID --query 'dataSourceSummaries[0].dataSourceId' --output text)

echo "Starting ingestion job..."
aws bedrock-agent start-ingestion-job --knowledge-base-id $KB_ID --data-source-id $DATA_SOURCE_ID

echo "✅ Ingestion job started. Check status with:"
echo "aws bedrock-agent list-ingestion-jobs --knowledge-base-id $KB_ID --data-source-id $DATA_SOURCE_ID"
""")

    upload_script.chmod(0o755)
    print(f"\n📝 Upload script created: {upload_script}")
    print(f"   Run it after deployment: ./scripts/upload_stories.sh")


if __name__ == "__main__":
    main()
