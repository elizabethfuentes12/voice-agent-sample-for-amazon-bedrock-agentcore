#!/bin/bash
set -e

# Create AgentCore deployment package for ARM64
# Usage: ./create_deployment_package.sh /path/to/agent_code

AGENT_CODE_DIR="$1"

if [ -z "$AGENT_CODE_DIR" ]; then
    echo "Usage: $0 <agent_code_dir>"
    exit 1
fi

cd "$AGENT_CODE_DIR"

# Clean previous build
rm -rf deployment_package deployment_package.zip

# Create deployment package directory
mkdir -p deployment_package

# Install dependencies for ARM64 using uv
uv pip install \
    --python-platform aarch64-manylinux2014 \
    --python-version 3.11 \
    --target=deployment_package \
    --only-binary=:all: \
    -r requirements.txt

# Create ZIP with dependencies
(
    cd deployment_package || exit 1
    zip -r ../deployment_package.zip . -q
)

# Add source files to ZIP root
zip deployment_package.zip practice_speaking_agent.py search_knowledge_base.py

# Cleanup
rm -rf deployment_package

echo "Deployment package created: $AGENT_CODE_DIR/deployment_package.zip"
