# Practice Speaking with Amazon Nova Sonic

An interactive application to practice English conversation using **Amazon Nova Sonic** (speech-to-speech) and **RAG** (Retrieval-Augmented Generation) with Amazon Bedrock Knowledge Bases.

## Overview

This application enables real-time conversational practice through bidirectional audio streaming with Amazon Nova Sonic. It combines speech-to-speech capabilities with contextual information retrieval from Knowledge Bases to provide natural, educational conversations.

**Key Features:**
- Real-time bidirectional audio streaming
- RAG integration with Amazon Bedrock Knowledge Bases
- Tool use orchestration (Knowledge Base, MCP, Strands Agent)
- Configurable system prompts and voice selection
- Event visualization for learning and debugging

## Architecture

For architectures that require an internet-exposed connection to serve mobile or web clients, the following approach is recommended:

![architecture](./static/nova-sonic-sample-architecture.png)

The project includes two core components:
- A Python-based WebSocket server that manages the bidirectional streaming connection with Nova Sonic.
- A React front-end application that communicates with the S2S system through the WebSocket server.


## Repository Structure
```
camila-practice-speaking/
├── python-server/                      # WebSocket server
│   ├── server.py                       # Main entry point
│   ├── s2s_session_manager.py          # Bidirectional streaming logic
│   ├── s2s_events.py                   # Nova Sonic event utilities
│   ├── bedrock_knowledge_bases.py      # Knowledge Base integration
│   ├── strands_agent.py                # Strands Agent implementation
│   ├── mcp_client.py                   # MCP client
│   └── requirements.txt                # Python dependencies
├── react-client/                       # Web client
│   ├── src/
│   │   ├── helper/
│   │   │   ├── audioHelper.js          # Audio encoding/decoding
│   │   │   └── s2sEvents.js            # S2S event utilities
│   │   ├── App.js                      # Layout and navigation
│   │   ├── s2s.js                      # Main S2S interface
│   │   └── s2s.css                     # Styles
│   └── package.json                    # React dependencies
├── static/                             # Images and assets
├── README.md                           # This file
├── LICENSE                             # MIT-0 License
├── CODE_OF_CONDUCT.md                  # Code of Conduct
└── CONTRIBUTING.md                     # Contribution guidelines
```

## Prerequisites

- Python 3.12+
- Node.js 14+ and npm
- AWS account with Amazon Bedrock access
- AWS credentials configured locally
- `uv` package manager ([installation guide](https://docs.astral.sh/uv/getting-started/installation/))

## Installation

Clone the repository:
    
```bash
git clone <repository-url>
cd camila-practice-speaking
```

### Python WebSocket Server Setup

1. Create and activate virtual environment:
    ```bash
    cd python-server
    python3 -m venv .venv
    source .venv/bin/activate  # On Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    ```

2. Configure environment variables:
    
    ```bash
    # Required: AWS credentials
    export AWS_ACCESS_KEY_ID="YOUR_AWS_ACCESS_KEY_ID"
    export AWS_SECRET_ACCESS_KEY="YOUR_AWS_SECRET"
    export AWS_DEFAULT_REGION="us-east-1"

    # Required: WebSocket configuration
    export HOST="localhost"
    export WS_PORT=8081

    # Optional: Health check endpoint (for ECS/EKS deployment)
    export HEALTH_PORT=8082

    # Optional: Knowledge Base integration
    export KB_REGION='us-east-1'
    export KB_ID='YOUR_KNOWLEDGE_BASE_ID'

    # Optional: MCP integration
    export AWS_PROFILE='YOUR_AWS_PROFILE'
    ```

3. Start the server:

    **Basic mode:**
    ```bash
    python server.py
    ```

    **With MCP integration:**
    ```bash
    python server.py --agent mcp
    ```

    **With Strands Agent:**
    ```bash
    python server.py --agent strands
    ```

⚠️ **Keep the server running** before starting the React app.

### React Frontend Setup

In a new terminal:

```bash
cd react-client
npm install

# Configure WebSocket URL
export REACT_APP_WEBSOCKET_URL='ws://localhost:8081'

# Start the application
npm start
```

The application will open at `http://localhost:3000`

## Browser Compatibility

⚠️ **This application requires Google Chrome** or Chromium-based browsers. The WebSocket audio streaming requires 16kHz sample rate, which Firefox and Safari do not support natively.

## Usage

1. **Start a Session**: Click "Start Session" to begin streaming
2. **Configure Settings**: Customize system prompts, voice selection, and tool use
3. **Speak**: Allow microphone access and start speaking in English
4. **Listen**: Nova Sonic responds in real-time with natural speech
5. **View Events**: Check the event log to see S2S events and tool calls

## Tool Use Integration

The application supports multiple tool integrations:

### Knowledge Base Tool (`getKbTool`)
- Retrieves contextual information from Amazon Bedrock Knowledge Base
- Semantic search with top 3 results
- Requires `KB_ID` and `KB_REGION` environment variables

### Date Tool (`getDateTool`)
- Returns current UTC date and time
- Built-in tool, no configuration needed

### Location MCP Tool (`locationMcpTool`)
- Integration with AWS Location Service via [MCP](https://modelcontextprotocol.io/introduction)
- Requires `AWS_PROFILE` with Location Service permissions
- Enable with `--agent mcp` flag

### External Agent (`externalAgent`)
- Advanced orchestration with [Strands Agent](https://community.aws/content/2xCUnoqntk2PnWDwyb9JJvMjxKA/step-by-step-guide-setting-up-a-strands-agent-with-aws-bedrock)
- Combines Location Service and Weather Tool
- Enable with `--agent strands` flag

## Known Issues

- **State Management**: After frequent conversation start/stop actions, refresh the page to resolve state issues
- **Browser Support**: Only Chrome/Chromium-based browsers are supported
- **UI Purpose**: This interface is designed for demonstrations and learning, not production use

## Use Cases

- **English Conversation Practice**: Natural conversations with contextual feedback
- **Tutorial Systems**: Interactive Q&A with Knowledge Base context
- **Customer Service Training**: Practice service scenarios with voice interaction
- **Language Learning**: Multi-voice practice with native speaker simulations

## Resources

- [Amazon Nova Sonic User Guide](https://docs.aws.amazon.com/nova/latest/userguide/speech.html)
- [Amazon Nova Sonic Workshop](https://catalog.workshops.aws/amazon-nova-sonic-s2s/en-US)
- [Blog Post: Mejora tu English Speaking con Amazon Nova Sonic y RAG](https://dev.to/camila_hinojosa_anez/mejora-tu-english-speaking-con-amazon-nova-sonic-y-rag-3gd1)

---

## Contributing

Contributions are welcome! See [CONTRIBUTING](CONTRIBUTING.md) for more information.

---

## Security

If you discover a potential security issue in this project, notify AWS/Amazon Security via the [vulnerability reporting page](http://aws.amazon.com/security/vulnerability-reporting/). Please do **not** create a public GitHub issue.

---

## License

This library is licensed under the MIT-0 License. See the [LICENSE](LICENSE) file for details.