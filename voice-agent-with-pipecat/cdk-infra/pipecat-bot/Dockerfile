FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for Whisper and Coqui TTS
RUN apt-get update && apt-get install -y \
    gcc \
    ffmpeg \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download Whisper model at build time (cache in image)
RUN python -c "import whisper; whisper.load_model('base.en')"

# Copy bot code
COPY bot.py agentcore_service.py ./

# Run the bot
CMD ["python", "bot.py"]
