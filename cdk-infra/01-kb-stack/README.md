# Stack 01 - Knowledge Base with S3 Vectors

Bedrock Knowledge Base with S3 Vectors backend that automatically uploads and indexes 20 English learning stories on stack creation. Includes pronunciation guides, grammar lessons, idioms, phrasal verbs, and false friends for Spanish speakers learning English.

![AWS CDK](https://img.shields.io/badge/AWS%20CDK-2.253.1-orange) ![Python](https://img.shields.io/badge/Python-3.12-blue) ![Bedrock](https://img.shields.io/badge/Amazon%20Bedrock-Knowledge%20Base-green) ![S3 Vectors](https://img.shields.io/badge/S3%20Vectors-Serverless-purple)

---

## Architecture

![Architecture](./imgs/architecture.png)

## What This Stack Does

Deploys a complete Bedrock Knowledge Base infrastructure with automatic content population:

- **20 pre-loaded educational stories** covering pronunciation, grammar, vocabulary, and conversation
- **S3 Vectors backend** (most economical vector storage option)
- **Automatic ingestion** on stack creation (no manual upload needed)
- **Custom Resource Lambdas** for vector bucket creation, story upload, and KB sync
- **Test notebook** with sample queries to validate deployment

Perfect for building an English conversation practice AI agent with persistent, searchable educational content.

---

## Results

| Metric | Value |
|--------|-------|
| **Documents Indexed** | 20 stories |
| **Vector Backend** | S3 Vectors (serverless) |
| **Deployment Time** | ~2 minutes |
| **Retrieval Scores** | 0.50 - 0.66 (excellent relevance) |
| **Auto-Sync** | ✅ Enabled on every deploy |
| **Cost** | <$1/month (vectors only) |

**Sample Query Results:**
```
Query: "How do I pronounce the TH sound?"
→ Score: 0.66 | Source: 05-th-sounds-practice.txt
→ Exact match with pronunciation guide

Query: "What's the difference between embarazada and embarrassed?"
→ Score: 0.51 | Source: 03-false-friends-english-spanish.txt
→ Returns false friends explanation
```

---

## Quick Start

### Prerequisites

- AWS account with Bedrock access
- AWS CDK CLI: `npm install -g aws-cdk`
- Python 3.12+
- AWS credentials configured

### Deploy

```bash
# 1. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Bootstrap CDK (first time only)
cdk bootstrap

# 4. Deploy stack (auto-uploads 20 stories and syncs KB)
cdk deploy --require-approval never

# 5. Get Knowledge Base ID from output
# Output: PracticeSpeaking-KB-dev.KnowledgeBaseId = 30EAQWDTTE
```

### Test the Knowledge Base

```bash
# Run the test notebook
jupyter lab test_knowledge_base.ipynb

# Or use Python directly
python3 << EOF
import boto3
ssm = boto3.client('ssm', region_name='us-east-1')
bedrock = boto3.client('bedrock-agent-runtime', region_name='us-east-1')

kb_id = ssm.get_parameter(Name='/practice-speaking-v2/knowledge-base/kb-id')['Parameter']['Value']

response = bedrock.retrieve(
    knowledgeBaseId=kb_id,
    retrievalQuery={'text': "What are common English idioms?"},
    retrievalConfiguration={'vectorSearchConfiguration': {'numberOfResults': 2}}
)

for result in response['retrievalResults']:
    print(f"Score: {result['score']:.4f}")
    print(result['content']['text'][:200])
EOF
```

---

## Files

| File/Directory | Purpose |
|----------------|---------|
| `app.py` | CDK entry point, creates stack |
| `kb_stack/kb_stack.py` | Stack definition |
| `knowledge_base/knowledge_base_s3.py` | KB construct with S3 Vectors, auto-upload, and sync |
| `lambdas/code/vector_creator/` | Custom Resource to create S3 Vector Bucket and Index |
| `lambdas/code/stories_uploader/` | Custom Resource to upload 20 stories to S3 |
| `lambdas/code/stories_uploader/stories_content.py` | 20 embedded educational stories |
| `lambdas/code/kb_sync/` | Custom Resource to auto-sync KB after upload |
| `stories/` | Story files (for reference, not deployed) |
| `test_knowledge_base.ipynb` | Jupyter notebook with sample queries |
| `cdk.json` | CDK configuration |
| `requirements.txt` | Python dependencies |

---

## How It Works

### Deployment Flow

The stack automatically executes these steps on `cdk deploy`:

1. **Create S3 Bucket** for source documents
2. **Create S3 Vector Bucket and Index** via Custom Resource Lambda
   - Uses `boto3.client('s3vectors')` to create vector storage
   - Dimension: 1024 (Titan Embeddings V2)
   - Distance metric: Euclidean
3. **Upload 20 Stories** via Custom Resource Lambda
   - Stories embedded in Lambda code (no external dependencies)
   - Covers: pronunciation, grammar, vocabulary, idioms, false friends
4. **Create Bedrock Knowledge Base**
   - Storage: S3 Vectors (serverless, economical)
   - Embeddings: Titan Embeddings V2
5. **Create Data Source** pointing to S3 bucket
6. **Auto-Sync Knowledge Base** via Custom Resource Lambda
   - Starts ingestion job automatically
   - Waits for completion (with 2-minute timeout)
   - No manual sync needed

### Educational Content Included

The 20 stories cover:

**Pronunciation (6 stories):**
- TH sounds (voiced vs voiceless)
- R and L sounds (minimal pairs)
- Vowel sounds (short vs long)

**Grammar (7 stories):**
- Present perfect tense
- Modal verbs (can, could, should, must)
- Prepositions of time and place
- Question formation
- Past tense storytelling
- Future tense
- Adjective order
- Comparative adjectives

**Vocabulary (5 stories):**
- Common idioms (break the ice, raining cats and dogs)
- Phrasal verbs (wake up, get up, hang out)
- False friends (embarazada vs embarrassed, actualmente vs actually)
- Contractions (I'm, you're, won't)

**Conversation (2 stories):**
- Small talk topics
- Job interview language
- Polite requests

**Classic Story (1 story):**
- The Tortoise and the Hare by Aesop

All stories include:
- ✅ Practice questions
- ✅ Example sentences
- ✅ Spanish translations where applicable
- ✅ Tips for Spanish speakers

---

## Architecture

### Stack Resources

```
┌─────────────────────────────────────────────────────────────┐
│                    01-kb-stack (CDK)                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐         ┌────────────────────────┐       │
│  │  S3 Bucket   │────────▶│  Bedrock Knowledge Base│       │
│  │  (Stories)   │         │  (Titan Embeddings V2) │       │
│  └──────────────┘         └────────────────────────┘       │
│        │                            │                        │
│        │                            │                        │
│        ▼                            ▼                        │
│  ┌──────────────┐         ┌────────────────────────┐       │
│  │  Lambda      │         │  S3 Vectors            │       │
│  │  Upload      │         │  (Bucket + Index)      │       │
│  │  Stories     │         │  Dimension: 1024       │       │
│  └──────────────┘         └────────────────────────┘       │
│        │                            │                        │
│        └────────────────┬───────────┘                        │
│                         ▼                                    │
│                  ┌──────────────┐                           │
│                  │  Lambda      │                           │
│                  │  KB Sync     │                           │
│                  │  (Ingestion) │                           │
│                  └──────────────┘                           │
│                                                              │
│  SSM Parameters:                                            │
│  • /practice-speaking-v2/knowledge-base/kb-id              │
│  • /practice-speaking-v2/knowledge-base/stories-bucket     │
│  • /practice-speaking-v2/knowledge-base/vectors-bucket     │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Custom Resources

Three Lambda-backed Custom Resources handle provisioning:

1. **VectorCreator** (`lambdas/code/vector_creator/`)
   - Creates S3 Vector Bucket using `s3vectors` API
   - Creates Vector Index with Bedrock metadata configuration
   - Returns bucket ARN and index ARN to CloudFormation
   - Handles idempotency (safe to re-run)

2. **StoriesUploader** (`lambdas/code/stories_uploader/`)
   - Uploads 20 embedded stories to S3 bucket
   - Stories defined in `stories_content.py` (9KB of content)
   - Runs on stack Create and Update
   - No external dependencies (all content embedded)

3. **KBSync** (`lambdas/code/kb_sync/`)
   - Starts Bedrock ingestion job after stories are uploaded
   - Waits up to 2 minutes for completion
   - Returns success even if still in progress (non-blocking)
   - Ensures KB is ready to use immediately after deployment

### S3 Vectors Backend

Why S3 Vectors instead of OpenSearch Serverless?

| Feature | S3 Vectors | OpenSearch Serverless |
|---------|------------|----------------------|
| **Cost** | <$1/month | $500+/month (OCU minimum) |
| **Setup** | Single API call | VPC, encryption, policies |
| **Scalability** | Automatic | Manual OCU tuning |
| **Best for** | <100K docs | 100K+ docs with complex filters |

For this use case (20 educational stories), S3 Vectors is the economical choice.

---

## References

- [Amazon Bedrock Knowledge Bases](https://aws.amazon.com/bedrock/knowledge-bases/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [S3 Vectors Documentation](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [Titan Embeddings V2](https://docs.aws.amazon.com/bedrock/latest/userguide/titan-embedding-models.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [AWS CDK Python](https://docs.aws.amazon.com/cdk/v2/guide/work-with-cdk-python.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [CloudFormation Custom Resources](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/template-custom-resources.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)

---

## Troubleshooting

| Symptom | Resolution |
|---------|------------|
| `KeyError: 'vectorBucketArn'` in VectorCreator Lambda | S3 Vectors API returns nested response structure. Fixed by using `response['vectorBucket']['vectorBucketArn']` instead of `response['vectorBucketArn']`. Already handled in current code. |
| `Access denied: s3vectors:QueryVectors` | IAM role needs `s3vectors:*` on `arn:aws:s3vectors:region:account:bucket/name/*`. Resource format is `bucket/` not `vector-bucket/`. Already configured correctly in stack. |
| Custom Resource stuck "CREATE_IN_PROGRESS" | Lambda didn't send response to CloudFormation. Check CloudWatch Logs for the Lambda function. All handlers include `send_response()` calls. |
| Knowledge Base shows 0 documents indexed | Ingestion job may still be running. Check status: `aws bedrock-agent list-ingestion-jobs --knowledge-base-id <KB_ID> --data-source-id <DS_ID>` |
| Stack fails with "unable to assume role" | IAM role's DefaultPolicy not fully propagated. Stack includes explicit `node.add_dependency(kb_role_policy)` to prevent this. |
| Deployment fails on re-run | S3 Vector Bucket/Index already exist from previous failed deploy. Delete manually: `aws s3vectors delete-index ...` then `aws s3vectors delete-vector-bucket ...` |

---

## FAQ

### How do I add more stories?

Edit `lambdas/code/stories_uploader/stories_content.py` and add new entries to the `STORIES` dict:

```python
STORIES = {
    '21-new-story.txt': """Your content here...""",
    # ... existing stories
}
```

Then redeploy: `cdk deploy`. The StoriesUploader Lambda will automatically upload new files.

### Can I use OpenSearch Serverless instead of S3 Vectors?

Yes, replace the `storage_configuration` in `knowledge_base_s3.py`:

```python
storage_configuration=bedrock.CfnKnowledgeBase.StorageConfigurationProperty(
    type="OPENSEARCH_SERVERLESS",
    opensearch_serverless_configuration=bedrock.CfnKnowledgeBase.OpenSearchServerlessConfigurationProperty(
        collection_arn=collection_arn,
        vector_index_name="bedrock-knowledge-base-index",
        field_mapping=...
    )
)
```

Note: OpenSearch Serverless costs ~$500/month minimum (2 OCUs). S3 Vectors is <$1/month for this use case.

### How do I query the Knowledge Base from my application?

Use the `bedrock-agent-runtime` client:

```python
import boto3

bedrock = boto3.client('bedrock-agent-runtime', region_name='us-east-1')

response = bedrock.retrieve(
    knowledgeBaseId='YOUR_KB_ID',
    retrievalQuery={'text': 'Your query here'},
    retrievalConfiguration={
        'vectorSearchConfiguration': {
            'numberOfResults': 5
        }
    }
)

for result in response['retrievalResults']:
    print(result['content']['text'])
```

The KB ID is in SSM Parameter Store: `/practice-speaking-v2/knowledge-base/kb-id`

### How do I re-sync the Knowledge Base manually?

```bash
KB_ID=$(aws ssm get-parameter --name /practice-speaking-v2/knowledge-base/kb-id --query 'Parameter.Value' --output text)
DS_ID=$(aws bedrock-agent list-data-sources --knowledge-base-id $KB_ID --query 'dataSourceSummaries[0].dataSourceId' --output text)

aws bedrock-agent start-ingestion-job \
  --knowledge-base-id $KB_ID \
  --data-source-id $DS_ID
```

### What happens if I destroy the stack?

All resources are configured with `RemovalPolicy.DESTROY`:
- S3 bucket deleted (with auto-delete for objects)
- S3 Vector Bucket deleted
- Vector Index deleted
- Knowledge Base deleted
- SSM parameters deleted

The stack cleans up completely with `cdk destroy`.

---

## Contributing

Contributions are welcome! See [CONTRIBUTING](../../CONTRIBUTING.md) for more information.

---

## Security

If you discover a potential security issue in this project, notify AWS/Amazon Security via the [vulnerability reporting page](http://aws.amazon.com/security/vulnerability-reporting/). Please do **not** create a public GitHub issue.

---

## License

This library is licensed under the MIT-0 License. See the [LICENSE](../../LICENSE) file for details.
