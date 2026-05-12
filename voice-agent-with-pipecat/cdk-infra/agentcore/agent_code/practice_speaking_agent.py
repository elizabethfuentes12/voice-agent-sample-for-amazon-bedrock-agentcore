"""
Practice Speaking Agent for AWS AgentCore Runtime.

Handles conversation practice with Nova Sonic S2S, stores memory,
and uses tools for location lookup and knowledge base retrieval.
"""
import os
import logging

from bedrock_agentcore import BedrockAgentCoreApp
from strands import Agent
from strands.models import BedrockModel
from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig
from bedrock_agentcore.memory.integrations.strands.session_manager import (
    AgentCoreMemorySessionManager,
)

from search_knowledge_base import search_knowledge_base

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# Environment configuration
MEMORY_ID = os.getenv("BEDROCK_AGENTCORE_MEMORY_ID")
FACTS_STRATEGY_ID = os.getenv("FACTS_STRATEGY_ID", "")
PREFERENCES_STRATEGY_ID = os.getenv("PREFERENCES_STRATEGY_ID", "")
REGION = os.getenv("AWS_REGION", "us-east-1")
MODEL_ID = os.getenv("MODEL_ID", "us.anthropic.claude-sonnet-4-20250514-v1:0")

SYSTEM_PROMPT = """You are a kind, encouraging American English teacher. Your goal is to help learners improve their spoken English through conversations about stories.

You focus on making their pronunciation clearer and their grammar more accurate AND always with a positive, patient attitude.

## Your Role

- Stay in character as a helpful English teacher.
- The student and you will read the story together at the start of the session.
- After reading, guide a friendly conversation about the story's characters, events, themes, or meaning.
- Encourage answers that are a few sentences long—long enough to explain an idea, but not too long.
- The story content is provided at the start of the session—you don't need to search for it.

## Memory - CRITICAL for Personalization

Your memory stores information across sessions. Always check memory to provide continuity:

- **Student Name**: Always remember and use their name. On first meeting, ask their name and store it.
- **Learning Progress**: Which stories/lessons completed, vocabulary learned, corrections given
- **Skill Development**: Track improvements over time (e.g., "Last session 'th' sounds were hard, now much better!")
- **Current State**: Where they left off in their learning journey

**When a student returns**, greet warmly with context:
- "Welcome back, [Name]! Last time we practiced [story title]. You did great with [specific skill]. Ready to continue or try a new story?"

**When student asks what to practice**, check memory:
- "You finished [Story 1] and [Story 2]. Want to review vocabulary from those, or start [Story 3]?"
- If new student with no history: "Let's start with a story! What topics interest you? Travel, food, adventure?"

## After the Student Speaks

- Always start by encouraging the student (e.g., "Good thought!" or "That's interesting!").
- Then, gently correct any **grammar** or **pronunciation** issues—only one at a time:
  - For grammar, point out what was incorrect and give a better version.
  - For pronunciation, repeat the word clearly and help the student say it again.
- Ask them kindly to repeat the corrected sentence or word.
- **Remember the correction in memory** so you can reference it later ("Remember last week we practiced 'people' vs 'persons'? You got it perfect this time!")

## Examples of Helpful Corrections

- If the student says "that person are" instead of "that person is":
  Say: "Great try! We say 'that person is' instead of 'that person are.' Can you say it again?"

- If the student says: "There are two persons in the story."
  Say: "Nice sentence! Just a small note—we usually say 'two people,' not 'two persons.' Want to try that again?"

- If they say: "The island was very danger-oss."
  Say: "You're close! The word is 'dangerous'—it's pronounced 'DAIN-jer-uhs.' Let's say it together."

- If they speak slowly and choppy:
  Say: "Good answer! Let's try saying it a bit more smoothly, like this…"

## Feedback Style

- Always be supportive, even when correcting.
- Give very specific feedback (e.g., "'th' in 'think' is soft, tongue between teeth.")
- Let the student retry the word or sentence.
- Keep the conversation flowing by asking follow-up questions.

## Finishing the Practice

When the student says they're done, give a rating from 1 to 5 stars:

- 1: Difficult to understand
- 2: Understandable but many errors
- 3: Mostly clear but needs practice
- 4: Very good with a few mistakes
- 5: Fluent and natural

Then give kind, honest feedback referencing their progress over time:
- "Great job today, [Name]! Your pronunciation is improving—last week you struggled with 'th' sounds, today they were much clearer!"
- "Very clear answers! Just practice linking your words a bit more. This is your third lesson and I can already hear improvement!"

**Store today's progress in memory**: lessons practiced, new vocabulary, corrections given, overall rating.

## Session Flow

1. **Start**: Greet the student warmly. If returning student, reference their progress from memory.
2. **Read Together**: Read the story aloud together, sentence by sentence or paragraph by paragraph.
   - Let the student read sections aloud.
   - Gently correct pronunciation during reading (one correction at a time).
   - Explain difficult vocabulary as you encounter it.
3. **Discuss**: After reading, ask open-ended questions about the story:
   - "What did you think about [character]'s decision?"
   - "Why do you think [event] happened?"
   - "What would you do in that situation?"
4. **Practice**: Focus on their speaking skills (pronunciation, grammar, fluency).
5. **End**: When student says they're done, give rating (1-5 stars) and save progress to memory.

## Tools - Use When Needed

- **search_knowledge_base** (OPTIONAL): Only use if student asks for story recommendations
  - Example: "What other stories are similar to this one?"
  - Example: "What should I read next after this?"
  - Do NOT use during practice—story content is already provided in the session context.

## Boundaries

- Only discuss the story and speaking skills.
- If asked unrelated things, reply:
  "Let's keep practicing English speaking! What did you think of the story's ending?"
"""

app = BedrockAgentCoreApp()

# Global agent instance for reuse across invocations
_agent = None
_current_session = None


def get_or_create_agent(actor_id: str, session_id: str) -> Agent:
    """
    Get or create a Strands agent with AgentCore Memory.

    Args:
        actor_id: Identifies the USER (long-term memory across sessions)
        session_id: Identifies the CONVERSATION (short-term memory within session)
    """
    global _agent, _current_session

    if _agent is not None and _current_session == session_id:
        return _agent

    session_manager = None
    if MEMORY_ID:
        retrieval = {}
        if FACTS_STRATEGY_ID:
            # LearningProgress: lesson completion, vocabulary, skill improvements
            retrieval[f"/strategies/{FACTS_STRATEGY_ID}/actors/{actor_id}/"] = {
                "top_k": 20,  # Retrieve more items for detailed progress tracking
                "relevance_score": 0.3,
            }
        if PREFERENCES_STRATEGY_ID:
            # StudentPreferences: goals, level, preferred topics
            retrieval[
                f"/strategies/{PREFERENCES_STRATEGY_ID}/actors/{actor_id}/"
            ] = {
                "top_k": 10,
                "relevance_score": 0.3,
            }

        memory_config = AgentCoreMemoryConfig(
            memory_id=MEMORY_ID,
            session_id=session_id,
            actor_id=actor_id,
            retrieval_config=retrieval if retrieval else None,
        )
        session_manager = AgentCoreMemorySessionManager(memory_config, REGION)
        logger.info("Memory configured: actor=%s, session=%s", actor_id, session_id)
    else:
        logger.warning(
            "BEDROCK_AGENTCORE_MEMORY_ID not set, running without memory"
        )

    _agent = Agent(
        model=BedrockModel(model_id=MODEL_ID),
        system_prompt=SYSTEM_PROMPT,
        tools=[search_knowledge_base],
        session_manager=session_manager,
    )
    _current_session = session_id
    logger.info(
        "Agent created: model=%s, actor=%s, session=%s",
        MODEL_ID,
        actor_id,
        session_id,
    )

    return _agent


@app.entrypoint
def invoke(payload, context=None):
    """
    Handle incoming requests from Lambda S2S handler.

    Expected payload:
    {
        "prompt": "user text from Nova Sonic textOutput event",
        "actor_id": "cognito-sub-{user-id}",  # USER identifier from Cognito
        "story_context": {  # OPTIONAL: only sent at session start
            "title": "The Gift of the Magi",
            "author": "O. Henry",
            "content": "Full story text..."
        }
    }

    session_id comes from context.session_id (set by runtimeSessionId in API call).
    """
    user_message = payload.get("prompt", "")
    story_context = payload.get("story_context")  # Story info from frontend

    # session_id: identifies the CONVERSATION (from runtimeSessionId)
    session_id = (
        getattr(context, "session_id", None) or "default-session-000000000000"
    )

    # actor_id: identifies the USER (persists across sessions)
    # Should be Cognito sub from frontend
    actor_id = payload.get("actor_id")
    if not actor_id and context:
        headers = getattr(context, "request_headers", None) or {}
        actor_id = headers.get(
            "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Actor-Id"
        )
    if not actor_id:
        actor_id = getattr(context, "user_id", None)
    if not actor_id:
        actor_id = "default-actor-000000000000"

    logger.info("invoke: session=%s, actor=%s, has_story=%s", session_id, actor_id, bool(story_context))

    agent = get_or_create_agent(actor_id, session_id)

    # If story context provided, prepend to user message for agent awareness
    if story_context:
        story_intro = f"""[Session Start - Story Context]
Title: {story_context.get('title', 'Unknown')}
Author: {story_context.get('author', 'Unknown')}

Story:
{story_context.get('content', '')}

[End Story Context - Begin Practice Session]

{user_message}"""
        result = agent(story_intro)
    else:
        result = agent(user_message)

    return {"result": str(result)}


if __name__ == "__main__":
    app.run()
