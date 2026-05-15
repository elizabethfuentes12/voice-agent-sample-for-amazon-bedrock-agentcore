import { z } from 'zod';
import { zodToJsonSchemaBody } from '@/lib/utils';
import { ToolDefinition } from '../common';
import { RetrieveCommand, BedrockAgentRuntimeClient } from '@aws-sdk/client-bedrock-agent-runtime';

const KB_ID = process.env.KB_ID; // From Stack 01 (automatically set by CDK)
const BEDROCK_REGION = process.env.BEDROCK_REGION || 'us-east-1';

const inputSchema = z.object({
  query: z
    .string()
    .describe(
      'Search query - can be story title, topic, level, or genre (e.g., "beginner story", "travel", "The Gift of the Magi")'
    ),
});

const name = 'search_knowledge_base';

const handler = async (input: z.infer<typeof inputSchema>) => {
  const { query } = input;

  try {
    if (!KB_ID) {
      throw new Error('KB_ID environment variable is not set');
    }

    const client = new BedrockAgentRuntimeClient({ region: BEDROCK_REGION });

    const command = new RetrieveCommand({
      knowledgeBaseId: KB_ID,
      retrievalQuery: {
        text: query,
      },
      retrievalConfiguration: {
        vectorSearchConfiguration: {
          numberOfResults: 3,
        },
      },
    });

    const response = await client.send(command);

    if (!response.retrievalResults || response.retrievalResults.length === 0) {
      return {
        found: false,
        message: 'No stories found matching your search. Try a different term or ask for a random story.',
      };
    }

    // Get the best matching story (highest score)
    const bestMatch = response.retrievalResults[0];
    const storyContent = bestMatch.content?.text || '';

    // Extract title from content or metadata
    const lines = storyContent.split('\n');
    const title = lines[0]?.replace(/^#\s*/, '') || 'Untitled Story';
    const content = lines.slice(1).join('\n').trim();

    return {
      found: true,
      story: {
        title: title,
        content: content || storyContent,
        score: bestMatch.score,
      },
      message: `Found a great story for you! Here it is:\n\n**${title}**\n\n${content}`,
    };
  } catch (error) {
    console.error('Knowledge Base search error:', error);
    return {
      found: false,
      error: 'Failed to search knowledge base',
      message: 'Sorry, I had trouble accessing the story library. Please try again.',
    };
  }
};

export const searchKnowledgeBaseTool: ToolDefinition<z.infer<typeof inputSchema>> = {
  name,
  handler,
  schema: inputSchema,
  toolSpec: () => ({
    name,
    description:
      'Search for English practice stories in the knowledge base. Use this when a student asks for a story to practice reading and conversation. Returns the full story content with title.',
    inputSchema: {
      json: JSON.stringify(zodToJsonSchemaBody(inputSchema)),
    },
  }),
};
