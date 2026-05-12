# Pipecat + Nova Sonic (Original by Camila Hinojosa)

> **Original implementation by [Camila Hinojosa](https://github.com/camila-hinojosa-anez)**  
> Source: [pipecat-nova-sonic-starter](https://github.com/camila-hinojosa-anez/pipecat-nova-sonic-starter)

This is the **reference implementation** showing Pipecat + Nova Sonic without AgentCore.

## What's Different?

| Feature | This Version (Original) | Our Version ([voice-agent-with-pipecat](../voice-agent-with-pipecat/)) |
|---------|------------------------|-------------------------------------------------------------------------|
| **LLM** | Nova Sonic (S2S) | AgentCore (text-based with Memory + KB) |
| **Memory** | None (stateless) | Persistent across sessions |
| **Knowledge Base** | None | Story catalog with RAG |
| **STT** | Nova Sonic (built-in) | Whisper (FREE) |
| **TTS** | Nova Sonic (built-in) | Coqui TTS (FREE) |
| **Purpose** | Simple voice chat | English practice tutor |

## Quick Start

```bash
# Clone Camila's original repo
git clone https://github.com/camila-hinojosa-anez/pipecat-nova-sonic-starter.git
cd pipecat-nova-sonic-starter

# Follow installation from her README
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Configure AWS credentials
cp .env.example .env
# Add: AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_REGION

# Run
python -m voice_agent.bot
```

Open http://localhost:7860/client and start talking!

## When to Use This vs Our Version?

### Use Camila's Original When:
- ✅ You want a simple voice chat bot
- ✅ You don't need memory or knowledge base
- ✅ You want to learn Pipecat basics
- ✅ You prefer Nova Sonic's integrated S2S

### Use Our AgentCore Version When:
- ✅ You need persistent memory (student progress)
- ✅ You need a knowledge base (stories catalog)
- ✅ You want FREE audio processing (Whisper + Coqui)
- ✅ You want to customize the agent logic (English tutor)

## Architecture Comparison

### Camila's Original (Simple Voice Chat)

```mermaid
graph LR
    Browser[Browser<br/>Microphone]
    Pipecat[Pipecat Pipeline]
    Nova[Amazon Nova Sonic<br/>S2S Model]
    
    Browser -->|Audio| Pipecat
    Pipecat <-->|Bidirectional Stream| Nova
    Nova -->|Audio Response| Pipecat
    Pipecat -->|Audio| Browser
    
    style Nova fill:#FF9900
    style Pipecat fill:#4A90E2
```

**Characteristics:**
- ✅ Simple architecture (3 components)
- ✅ Nova Sonic handles everything (STT + LLM + TTS)
- ✅ Stateless (no memory)
- ✅ Fast to set up
- ❌ No persistent memory
- ❌ No knowledge base

### Our Version (English Practice Tutor)

```mermaid
graph LR
    Browser[Browser<br/>Microphone]
    Pipecat[Pipecat Pipeline]
    Whisper[Whisper STT<br/>FREE]
    AgentCore[AgentCore Runtime<br/>English Tutor]
    Memory[AgentCore Memory<br/>Student Progress]
    KB[Knowledge Base<br/>Story Catalog]
    Coqui[Coqui TTS<br/>FREE]
    
    Browser -->|Audio| Pipecat
    Pipecat -->|Audio| Whisper
    Whisper -->|Text| AgentCore
    AgentCore -->|retrieve/store| Memory
    AgentCore -->|query stories| KB
    AgentCore -->|Response| Coqui
    Coqui -->|Audio| Pipecat
    Pipecat -->|Audio| Browser
    
    style Whisper fill:#00D084
    style Coqui fill:#00D084
    style AgentCore fill:#01A88D
    style Memory fill:#01A88D
    style KB fill:#01A88D
```

**Characteristics:**
- ✅ Modular architecture (7 components)
- ✅ FREE audio processing (Whisper + Coqui)
- ✅ Persistent memory across sessions
- ✅ Knowledge base with RAG
- ✅ Customizable agent logic
- ❌ More complex setup
- ❌ Requires more configuration

## Credits

**Original Author:** [Camila Hinojosa](https://github.com/camila-hinojosa-anez)  
**Original Repo:** [pipecat-nova-sonic-starter](https://github.com/camila-hinojosa-anez/pipecat-nova-sonic-starter)  
**Blog Post:** [Building Real-Time Voice AI with Pipecat and Amazon Nova Sonic](https://dev.to/camila_hinojosa_anez/)

## Resources

- [Pipecat Documentation](https://docs.pipecat.ai/)
- [Amazon Nova Sonic Docs](https://docs.aws.amazon.com/nova/latest/userguide/speech-bidirection.html)
- [Camila's Dev.to Profile](https://dev.to/camila_hinojosa_anez)
