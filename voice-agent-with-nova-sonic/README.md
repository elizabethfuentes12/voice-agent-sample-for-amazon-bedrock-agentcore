# Practice Speaking with Amazon Nova Sonic

Interactive English conversation practice powered by **Amazon Nova Sonic** (speech-to-speech), **Amazon Bedrock AgentCore**, and **RAG** with Bedrock Knowledge Bases.

**Author:** [Camila Hinojosa](https://www.linkedin.com/in/camila-hinojosa-anez) & [Elizabeth Fuentes](https://www.linkedin.com/in/lizfue/)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178C6?logo=typescript&logoColor=white) ![AWS CDK](https://img.shields.io/badge/AWS%20CDK-2.x-FF9900?logo=amazon-aws) ![Nova Sonic](https://img.shields.io/badge/Amazon-Nova%20Sonic-01A88D) ![AgentCore](https://img.shields.io/badge/Bedrock-AgentCore-01A88D) ![License](https://img.shields.io/badge/License-MIT--0-green)

---

## Overview

Personalized English tutor that **remembers your progress** across sessions. Practice conversations about stories with real-time pronunciation feedback, grammar corrections, and progress tracking.

**Key Features:**
- ✅ Real-time bidirectional audio streaming (Amazon Nova Sonic S2S)
- ✅ Persistent student memory (name, vocabulary, corrections, progress)
- ✅ Story-based conversation practice with RAG (34 English learning stories)
- ✅ Grammar and pronunciation corrections (one at a time)
- ✅ Serverless architecture with Next.js frontend
- ✅ Production-grade security (Cognito authentication)

---

## How It Works

Complete flow from the student's perspective:

![Student flow diagram showing authentication, bidirectional audio conversation with AI agent accessing memory database and story catalog, ending with persistent progress storage](./images/flow-diagram.png)

### Key Features

- **Persistent Memory**: Agent remembers your name, progress, and corrections across all sessions
- **Real-Time Audio**: Speak naturally, agent responds immediately (no button pressing)
- **Smart Context**: Agent checks your history before responding
- **Story-Based Learning**: 20+ practice stories with pronunciation and grammar guides
- **Personalized Teaching**: One correction at a time, tailored to your level

### Example

**First Session:**
```
You: "Hello, I want to practice English."
Nova: "Hi! I'm Nova. What's your name?"
You: "My name is Maria."
Nova: "Nice to meet you, Maria!"
```

**Second Session (1 week later):**
```
You: "Hello."
Nova: "Welcome back, Maria! Last time you practiced 
      'The Gift of the Magi'. Your 'th' pronunciation 
      improved. Ready to continue?"
```

---

## Architecture

Simple overview of the three-stack architecture:

![Three-stack serverless architecture diagram: Stack 01 Knowledge Base with S3 and Bedrock, Stack 02 AgentCore Memory, Stack 03 Nova Sonic App with Cognito, Lambda, API Gateway, AppSync, and DynamoDB](./images/architecture-simple.png)

Detailed AWS architecture:

![AWS architecture diagram showing data flow from user authentication through API Gateway, Lambda with AgentCore Runtime, bidirectional Nova Sonic audio streaming, real-time AppSync Events, persistent Memory and Knowledge Base access](./images/architecture.gif)

### Three Independent Stacks

| Stack | Description | Key Services |
|-------|-------------|--------------|
| **Stack 01: Knowledge Base** | English practice stories with semantic search | S3 + Bedrock Knowledge Base |
| **Stack 02: AgentCore Memory** | Persistent student progress tracking | Bedrock AgentCore Memory |
| **Stack 03: Nova Sonic App** | Complete serverless voice app | Cognito, Lambda, AgentCore Runtime, AppSync, DynamoDB |

### Data Flow

1. **User** authenticates via Amazon Cognito
2. **Frontend** (Next.js) connects via API Gateway + Lambda Function URL (streaming)
3. **Lambda Service Handler** invokes AgentCore Runtime
4. **AgentCore Runtime** processes requests using:
   - **Amazon Nova Sonic** - Bidirectional S2S audio streaming
   - **AgentCore Memory** (Stack 02) - Retrieve/store student progress
   - **Bedrock Knowledge Base** (Stack 01) - Search stories via tool
5. **AppSync Events** push real-time updates back to frontend
6. **DynamoDB** stores session message history

---

## Memory System - How It Works

### Overview

The app uses **Bedrock AgentCore Memory** with semantic search to maintain conversation context across sessions. Memory is stored per student (identified by Cognito `sub`) and persists indefinitely.

For detailed TypeScript implementation, see [Stack 03 README](./cdk-infra/03-serverless-nova-sonic-app/README.md#memory-implementation).

### Memory Strategies

Stack 02 creates a Memory with two strategies:

| Strategy | Namespace | Purpose | Storage |
|----------|-----------|---------|---------|
| **SemanticMemoryStrategy** | `/facts/{actorId}/` | Learning progress: stories completed, vocabulary learned, corrections given | Automatically indexed for semantic search |
| **UserPreferenceMemoryStrategy** | `/preferences/{actorId}/` | Student preferences: name, goals, English level, favorite topics | Key-value store |

### Code Implementation

**1. Saving Memory Records** (`app/src/agent/events.ts`):

```typescript
import { AgentCoreMemoryClient } from '@/lib/agentcore-memory';

const memoryClient = new AgentCoreMemoryClient();

// After each message is finalized, save to memory
await memoryClient.saveMessage(
  actorId,      // Cognito sub (user ID)
  sessionId,    // Current conversation session
  'user',       // Role: 'user' or 'assistant'
  cleanedContent  // Message text
);
```

**2. Retrieving Memory with Semantic Search** (`app/src/agent/index.ts`):

```typescript
// At session start, retrieve relevant memories
const memoryClient = new AgentCoreMemoryClient();
const memoryRecords = await memoryClient.retrieveMemory(userId, 15);

// Format memory context for injection into system prompt
const formattedMemory = memoryRecords
  .map((r) => r.content?.text || '')
  .filter((text) => text.trim().length > 0)
  .join('\n');

const memoryContext = `
<previous_conversations>
Here are relevant exchanges from past sessions with this student (ranked by relevance):

${formattedMemory}

Use this context to maintain continuity - remember what the student has practiced, 
their name if mentioned, and build on previous lessons.
</previous_conversations>
`;

// Inject into system prompt
const system = `${systemPrompt}\n${memoryContext}`;
```

**3. Memory Client Implementation** (`app/src/lib/agentcore-memory.ts`):

```typescript
import {
  BedrockAgentCoreClient,
  BatchCreateMemoryRecordsCommand,
  RetrieveMemoryRecordsCommand,
} from '@aws-sdk/client-bedrock-agentcore';

export class AgentCoreMemoryClient {
  private client: BedrockAgentCoreClient;

  constructor() {
    this.client = new BedrockAgentCoreClient({ 
      region: process.env.BEDROCK_REGION || 'us-east-1' 
    });
  }

  /**
   * Save a message to AgentCore Memory
   */
  async saveMessage(
    actorId: string,
    sessionId: string,
    role: string,
    content: string
  ) {
    const command = new BatchCreateMemoryRecordsCommand({
      memoryId: process.env.MEMORY_ID,
      records: [{
        actorId,
        sessionId,
        namespaces: [`/facts/${actorId}/`],
        requestIdentifier: `req-${Date.now()}-${role}`,
        timestamp: new Date(),
        content: { 
          text: `${role === 'user' ? 'User' : 'Assistant'}: ${content}` 
        },
      } as any], // Type casting needed due to incomplete SDK types
    });

    const response = await this.client.send(command);
    console.log(`Memory saved for ${role}:`, response.successfulRecords?.length);
    return response;
  }

  /**
   * Retrieve semantically relevant memory records
   */
  async retrieveMemory(actorId: string, maxResults: number = 10) {
    const command = new RetrieveMemoryRecordsCommand({
      memoryId: process.env.MEMORY_ID,
      namespace: `/facts/${actorId}/`,
      searchCriteria: {
        // Semantic search query - finds most relevant memories
        searchQuery: 'student name learning progress conversation history practice topics',
        topK: maxResults,
      },
      maxResults,
    });

    const response = await this.client.send(command);
    const records = response.memoryRecordSummaries || [];

    console.log(`Retrieved ${records.length} relevant memory records for ${actorId}`);
    return records; // Already sorted by relevance score
  }
}
```

### Key Points

1. **Semantic Search**: Uses `RetrieveMemoryRecordsCommand` with `searchCriteria.searchQuery` to find the most relevant memories based on current context, not just chronological order.

2. **Actor ID**: The Cognito `sub` (UUID) uniquely identifies each student. All their memories are stored under `/facts/{sub}/`.

3. **Automatic Indexing**: AgentCore Memory automatically indexes records for semantic search - no manual vector embedding needed.

4. **Indexing Delay**: After saving a record, it takes ~2 minutes to be indexed and available for retrieval.

5. **Type Casting**: The TypeScript SDK types are incomplete (`actorId` and `sessionId` missing from `MemoryRecordCreateInput`), so we use `as any` to bypass type checking. The API accepts these fields correctly.

---

## Repository Structure

```
voice-agent-with-nova-sonic/
├── cdk-infra/                          # AWS CDK Infrastructure
│   ├── 01-kb-stack/                    # Stack 01: Knowledge Base + S3
│   │   ├── stories/                    # English practice stories
│   │   ├── app.py                      # CDK app entry point
│   │   └── kb_stack/                   # Stack definition
│   ├── 02-agentcore-stack/             # Stack 02: AgentCore Memory
│   │   ├── app.py                      # CDK app entry point
│   │   ├── agentcore_stack.py          # Simplified stack (Memory only)
│   │   └── agentcore_constructs/
│   │       └── agentcore_memory.py     # Memory with 2 strategies
│   └── 03-serverless-nova-sonic-app/   # Stack 03: Nova Sonic App
│       ├── cdk/                        # CDK infrastructure
│       │   ├── lib/
│       │   │   ├── cdk-stack.ts        # Main stack
│       │   │   └── constructs/
│       │   │       ├── agent.ts        # AgentCore Runtime
│       │   │       ├── auth.ts         # Cognito
│       │   │       ├── database.ts     # DynamoDB
│       │   │       ├── event-bus.ts    # AppSync Events
│       │   │       ├── memory.ts       # Memory reference
│       │   │       └── service.ts      # Lambda + API Gateway
│       │   └── bin/
│       │       └── cdk.ts              # Entry point
│       └── app/                        # Next.js frontend + agent
│           ├── src/
│           │   ├── agent/              # Agent runtime code
│           │   │   ├── index.ts        # Main agent handler
│           │   │   ├── events.ts       # Event processing + memory save
│           │   │   ├── nova-stream.ts  # Nova Sonic streaming
│           │   │   └── tools/
│           │   │       └── knowledge-base.ts  # KB search tool
│           │   ├── lib/
│           │   │   └── agentcore-memory.ts    # Memory client
│           │   └── app/
│           │       └── (root)/
│           │           └── components/
│           │               └── voice-chat-client.tsx  # Frontend UI
│           └── agent.Dockerfile        # Agent runtime container
├── architecture.drawio                 # Architecture diagram source
├── images/
│   └── architecture.jpg                # Exported architecture diagram
└── README.md                           # This file
```

---

## Quick Start

### Prerequisites

- AWS account with Bedrock, Lambda, Cognito access
- AWS CLI configured: `aws configure`
- Python 3.12+ (for Stack 01 and 02)
- Node.js 20+ (for Stack 03)
- CDK CLI: `npm install -g aws-cdk`
- Bootstrap CDK: `cdk bootstrap aws://ACCOUNT_ID/us-east-1`

### Deploy Stack 01: Knowledge Base

```bash
cd cdk-infra/01-kb-stack
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cdk deploy
```

**Output**: Knowledge Base ID saved to SSM Parameter Store

### Deploy Stack 02: AgentCore Memory

```bash
cd cdk-infra/02-agentcore-stack
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cdk deploy
```

**Output**: Memory ID and ARN (used by Stack 03)

### Deploy Stack 03: Nova Sonic App

```bash
cd cdk-infra/03-serverless-nova-sonic-app/cdk
npm ci
cdk deploy --require-approval never
```

**Output**: API Gateway URL (open in browser to use the app)

---

## Usage

1. Open the deployed URL (from Stack 03 output: `ServiceApiEndpointC0AA9658`)
2. Click "Sign Up" and create an account (email + password)
3. Verify your email (check spam folder)
4. Log in and click "Start Voice Chat"
5. Allow microphone access
6. Say "Hello" to Nova

**Example Conversation:**

```
User: "Hello, do you remember my name?"
Nova: "Welcome back, Elizabeth! Last time you practiced 'The Gift of the Magi'. 
       You did great with pronunciation. Ready to continue or try a new story?"

User: "I want a new story about travel."
Nova: [uses search_knowledge_base tool] "I found 'Around the World in 80 Days'. 
      Would you like to read this aloud together?"

User: "Yes"
Nova: "Great! I'll read the first paragraph, then you try..."
```

---

## System Prompt Philosophy

### Teaching Approach

**Keep responses SHORT (10-25 words):**
```typescript
const systemPrompt = `You are Nova, a kind American English teacher helping students practice speaking.

CRITICAL: Keep ALL responses SHORT (10-25 words). Let the student speak more than you.

- When asked for a story, use search_knowledge_base tool and share the story text
- After sharing, ask: "Would you like to read this aloud?"
- During discussion, ask simple questions about the story
- Give ONE gentle correction at a time, then ask student to repeat
- Always encourage before correcting`;
```

**Memory Usage:**
- Uses student's name consistently
- References past lessons: "Last time you practiced [story]..."
- Tracks corrections given: "Remember we practiced 'th' sounds? Much better now!"

---

## Cost Estimate

**Monthly cost for 100 active users (10 sessions each, 10 min/session):**

| Service | Cost | Pricing Page |
|---------|------|--------------|
| [Nova Sonic](https://aws.amazon.com/bedrock/nova/pricing/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el) | ~$40 | Speech-to-speech streaming |
| [AgentCore Runtime](https://aws.amazon.com/bedrock/agentcore/pricing/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el) | ~$20 | Agent execution |
| [Lambda](https://aws.amazon.com/lambda/pricing/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el) | ~$10 | Response streaming |
| [Bedrock Knowledge Bases](https://aws.amazon.com/bedrock/knowledge-bases/pricing/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el) | ~$8 | Story retrieval |
| [Cognito](https://aws.amazon.com/cognito/pricing/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el) | Free | < 50K MAUs |
| [DynamoDB](https://aws.amazon.com/dynamodb/pricing/?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el) | < $1 | Session storage |
| **Total** | **~$80/month** | |

---

## Troubleshooting

### Memory not persisting

**Cause:** Memory takes ~2 minutes to index after creation

**Solution:** Wait 2 minutes after first session, then test again

### "Retrieved 0 memory records"

**Check:**
1. Is `MEMORY_ID` environment variable set correctly in Lambda?
2. Has it been 2+ minutes since first conversation?
3. Check CloudWatch logs for "Memory saved" messages

### Nova talks too much

**Solution:** System prompt already shortened to emphasize brevity. If still too verbose, reduce `maxTokens` in inference configuration.

---

## Testing Locally

### Test Memory Retrieval

```bash
cd cdk-infra/03-serverless-nova-sonic-app/app
npm install
npx tsx test-memory-integration.ts
```

### Test Knowledge Base

```bash
cd cdk-infra/01-kb-stack
python test_knowledge_base.py
```

---

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## Security

If you discover a security issue, notify AWS/Amazon Security via the [vulnerability reporting page](http://aws.amazon.com/security/vulnerability-reporting/). Do **not** create a public GitHub issue.

---

## License

This project is licensed under the MIT-0 License. See the [LICENSE](LICENSE) file for details.

---

## References

- [Amazon Nova Sonic Documentation](https://docs.aws.amazon.com/nova/latest/userguide/what-is-nova.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [AgentCore Memory API](https://docs.aws.amazon.com/bedrock-agentcore/latest/APIReference/API_Memory.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
- [Lambda Response Streaming](https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html?trk=87c4c426-cddf-4799-a299-273337552ad8&sc_channel=el)
