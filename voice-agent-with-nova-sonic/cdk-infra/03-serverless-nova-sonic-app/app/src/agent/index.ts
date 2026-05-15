import type { EventsChannel } from 'aws-amplify/data';
import { MessageRepository } from '@/common/messageRepository';
import { NovaStream } from './nova-stream';
import './amplify';
import { SessionRepository } from '@/common/sessionRepository';
import { dispatchEvent, processResponseStream, initializeSubscription } from './events';
import { voiceConfigurations } from '@/lib/voices';
import { searchKnowledgeBaseTool } from './tools/knowledge-base';
import { closeMcpServers, getMcpToolSpecs } from '@/agent/tools/mcp';
import { McpConfig } from '@/common/schemas';
import { AgentCoreMemoryClient } from '@/lib/agentcore-memory';

export const main = async (
  sessionId: string,
  userId: string,
  systemPrompt: string,
  voiceId: string,
  mcpConfig: McpConfig
) => {
  let channel: EventsChannel | undefined = undefined;
  const context: { stream?: NovaStream } = {};
  const messageRepository = new MessageRepository();
  const sessionRepository = new SessionRepository();
  const startedAt = Date.now();
  let endReason = '';

  try {
    const voiceConfig = voiceConfigurations[voiceId];
    if (!voiceConfig) throw new Error(`Invalid voiceId: ${voiceId}`);

    // Retrieve user's memory context from AgentCore long-term memory
    const memoryClient = new AgentCoreMemoryClient();
    let memoryContext = '';
    try {
      const memoryRecords = await memoryClient.retrieveMemory(userId, 15);
      if (memoryRecords && memoryRecords.length > 0) {
        // Format memory context - records are already ranked by relevance
        const formattedMemory = memoryRecords
          .map((r) => r.content?.text || '')
          .filter((text) => text.trim().length > 0)
          .join('\n');

        if (formattedMemory.trim()) {
          memoryContext = `

<previous_conversations>
Here are relevant exchanges from past sessions with this student (ranked by relevance):

${formattedMemory}

Use this context to maintain continuity - remember what the student has practiced, their name if mentioned, and build on previous lessons.
</previous_conversations>
`;
          console.log(`Retrieved ${memoryRecords.length} relevant memory records for user ${userId}`);
        }
      }
    } catch (memError) {
      console.error('Failed to retrieve memory:', memError);
      // Continue without memory context if retrieval fails
    }

    const system = `
${systemPrompt}

${voiceConfig.additionalPrompt}
${memoryContext}
`.trim();

    await sessionRepository.updateSystemPrompt(userId, sessionId, system);

    console.log(`session ${sessionId} initialized`);

    const tools = [
      searchKnowledgeBaseTool,
    ];
    console.log(`Initializing mcp tools... ${Object.keys(mcpConfig.mcpServers).join(',')}`);
    const mcpTools = await getMcpToolSpecs(sessionId, mcpConfig);

    const channelPath = `/${process.env.EVENT_BUS_NAMESPACE}/user/${userId}/${sessionId}`;
    channel = await initializeSubscription(channelPath, context);
    console.log('Subscribed to the channel');

    // Without this sleep, the error below is sometimes thrown
    // "Subscription has not been initialized"
    await new Promise((s) => setTimeout(s, 1000));

    // Start response stream
    while (true) {
      console.log('starting/resuming a session');
      const chatHistory = await messageRepository.getMessages(sessionId);
      const stream = new NovaStream(sessionId, voiceId, system, tools, mcpTools);
      context.stream = stream;
      await stream.open(chatHistory);
      const res = await processResponseStream(channel, stream, sessionId, startedAt, userId);
      stream.close();
      if (res.state == 'success') {
        console.log(`session finished with state ${res.state}`);
        break;
      }
      // resume the session in the next loop
    }
  } catch (e) {
    console.error('Error in main process', e);
    endReason = (e as any).message ?? 'Internal Server Error';
  } finally {
    try {
      if (channel) {
        console.log('Sending "end" event...');
        await dispatchEvent(channel, { event: 'end', data: { reason: endReason } });

        console.log('Close the channel');
        channel.close();
      }
      await closeMcpServers();

      console.log('Session ended.');
    } catch (e) {
      console.error('Error during finalization', e);
    }
  }
};
