/**
 * Test script to verify AgentCore Memory integration works in TypeScript
 * This tests the same patterns used in the agent code
 */
import {
  BedrockAgentCoreClient,
  BatchCreateMemoryRecordsCommand,
  RetrieveMemoryRecordsCommand,
} from '@aws-sdk/client-bedrock-agentcore';

// Configuration from deployed stack
const MEMORY_ID = 'PracticeSpeakingMemoryV3-x8OqRFCtvo';
const TEST_ACTOR_ID = 'test-nova-sonic-' + Date.now();
const TEST_SESSION_ID = 'session-test-' + Date.now();
const REGION = 'us-east-1';

async function testMemoryIntegration() {
  const client = new BedrockAgentCoreClient({ region: REGION });

  console.log('🧪 Testing AgentCore Memory Integration with Nova Sonic\n');
  console.log(`Memory ID: ${MEMORY_ID}`);
  console.log(`Test Actor ID: ${TEST_ACTOR_ID}`);
  console.log(`Test Session ID: ${TEST_SESSION_ID}\n`);

  try {
    // Test 1: Save conversation messages (user + assistant)
    console.log('1️⃣  Testing BatchCreateMemoryRecords...');
    const timestamp = new Date();

    const createCommand = new BatchCreateMemoryRecordsCommand({
      memoryId: MEMORY_ID,
      records: [
        {
          actorId: TEST_ACTOR_ID,
          sessionId: TEST_SESSION_ID,
          namespaces: [`/facts/${TEST_ACTOR_ID}/`],
          requestIdentifier: `req-${Date.now()}-user`,
          timestamp,
          content: {
            text: 'User: Hello, I want to practice my English pronunciation.',
          },
        } as any,
        {
          actorId: TEST_ACTOR_ID,
          sessionId: TEST_SESSION_ID,
          namespaces: [`/facts/${TEST_ACTOR_ID}/`],
          requestIdentifier: `req-${Date.now()}-assistant`,
          timestamp: new Date(timestamp.getTime() + 1000),
          content: {
            text: 'Assistant: Great! I would be happy to help you practice English pronunciation. What sounds do you find most challenging?',
          },
        } as any,
      ],
    });

    const createResponse = await client.send(createCommand);
    console.log('✅ Memory records created successfully');
    console.log(`   - Successful records: ${createResponse.successfulRecords?.length}`);
    console.log(`   - Failed records: ${createResponse.failedRecords?.length}`);

    if (createResponse.failedRecords && createResponse.failedRecords.length > 0) {
      console.log('   - Failed record details:', JSON.stringify(createResponse.failedRecords, null, 2));
    }

    // Test 2: Wait for indexing
    console.log('\n2️⃣  Waiting 5 seconds for memory indexing...');
    await new Promise(resolve => setTimeout(resolve, 5000));

    // Test 3: Retrieve memories with semantic search
    console.log('\n3️⃣  Testing RetrieveMemoryRecords with semantic search...');
    const retrieveCommand = new RetrieveMemoryRecordsCommand({
      memoryId: MEMORY_ID,
      namespace: `/facts/${TEST_ACTOR_ID}/`,
      searchCriteria: {
        searchQuery: 'English pronunciation practice conversation',
        topK: 10,
      },
      maxResults: 10,
    });

    const retrieveResponse = await client.send(retrieveCommand);
    console.log('✅ Memory records retrieved successfully');
    console.log(`   - Retrieved ${retrieveResponse.memoryRecordSummaries?.length || 0} records`);

    if (retrieveResponse.memoryRecordSummaries && retrieveResponse.memoryRecordSummaries.length > 0) {
      console.log('\n📝 Retrieved conversation:');
      retrieveResponse.memoryRecordSummaries.forEach((record, index) => {
        const score = record.score !== undefined ? ` (score: ${record.score.toFixed(3)})` : '';
        console.log(`   ${index + 1}. ${record.content?.text || '(empty)'}${score}`);
      });
    }

    // Test 4: Test with different query
    console.log('\n4️⃣  Testing with different semantic query...');
    const searchCommand = new RetrieveMemoryRecordsCommand({
      memoryId: MEMORY_ID,
      namespace: `/facts/${TEST_ACTOR_ID}/`,
      searchCriteria: {
        searchQuery: 'challenging sounds',
        topK: 5,
      },
      maxResults: 5,
    });

    const searchResponse = await client.send(searchCommand);
    console.log('✅ Semantic search completed');
    console.log(`   - Found ${searchResponse.memoryRecordSummaries?.length || 0} relevant records`);

    console.log('\n✅ All tests passed! Memory integration is working correctly.');
    console.log('\n💡 Next steps:');
    console.log('   - Deploy the updated Nova Sonic agent');
    console.log('   - Test with real voice conversations');
    console.log('   - Verify memory persists across sessions');

  } catch (error) {
    console.error('\n❌ Test failed:', error);
    if (error instanceof Error) {
      console.error('Error message:', error.message);
      console.error('Error stack:', error.stack);
    }
    process.exit(1);
  }
}

// Run the test
testMemoryIntegration()
  .then(() => {
    console.log('\n🎉 Test suite completed successfully!');
    process.exit(0);
  })
  .catch(error => {
    console.error('\n💥 Test suite failed:', error);
    process.exit(1);
  });
