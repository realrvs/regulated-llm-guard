# syntax=mcr.microsoft.com/devcontainers/python:3.12
FROM python:3.12-slim

LABEL org.opencontainers.image.title="RegulatedLLMGuard" \
      org.opencontainers.image.description="Runtime AI-governance guard for regulated LLM domains — Python/NeMo Guardrails" \
      org.opencontainers.image.vendor="realrvs" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.source="https://github.com/realrvs/regulated-llm-guard"

WORKDIR /app

# Install system dependencies for transformers/spacy
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY python/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Python server and config
COPY python/server/ ./server/
COPY python/configs/ ./configs/
COPY python/pyproject.toml .

# Create logs and models directories
RUN mkdir -p /app/logs /app/models

# Default config
ENV GUARD_PORT=8000
ENV GUARD_HOST=0.0.0.0
ENV GUARD_CONFIG_DIR=./configs
ENV GUARD_MODE=shadow
ENV TRANSFORMERS_CACHE=/app/models

EXPOSE ${GUARD_PORT}

CMD ["python", "-m", "server.app"]
