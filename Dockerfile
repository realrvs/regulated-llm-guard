# syntax=mcr.microsoft.com/devcontainers/python:3.12
FROM python:3.12-slim

LABEL org.opencontainers.image.title="RegulatedLLMGuard" \
      org.opencontainers.image.description="Runtime AI-governance guard for regulated LLM domains — Python/NeMo Guardrails" \
      org.opencontainers.image.vendor="realrvs" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.source="https://github.com/realrvs/regulated-llm-guard"

WORKDIR /app

# Install dependencies
COPY python/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Python server and config
COPY python/server/ ./server/
COPY python/configs/ ./configs/
COPY python/pyproject.toml .

# Create logs directory
RUN mkdir -p /app/logs

# Default config
ENV GUARD_PORT=8000
ENV GUARD_HOST=0.0.0.0
ENV GUARD_CONFIG_DIR=./configs
ENV GUARD_MODE=shadow

EXPOSE ${GUARD_PORT}

CMD ["python", "-m", "server.app"]
