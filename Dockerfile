# syntax=mcr.microsoft.com/powershell:7.4-alpine-3.19
FROM mcr.microsoft.com/powershell:7.4-alpine-3.19

LABEL org.opencontainers.image.title="RegulatedLLMGuard" \
      org.opencontainers.image.description="Runtime AI-governance guard for regulated LLM domains" \
      org.opencontainers.image.vendor="realrvs" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.source="https://github.com/realrvs/regulated-llm-guard"

WORKDIR /app

COPY src/ ./src/
COPY guard.ps1 ./guard.ps1
COPY src/Service/Start-GuardService.ps1 ./src/Service/Start-GuardService.ps1

# Default config
ENV GUARD_PORT=5000
ENV GUARD_MODE=shadow
ENV GUARD_AUDIT_LOG_PATH=/var/log/guard-audit.ndjson

RUN mkdir -p /var/log

EXPOSE ${GUARD_PORT}

CMD ["pwsh", "-NoLogo", "-NoProfile", "./src/Service/Start-GuardService.ps1", "-Port", "${GUARD_PORT}"]
