# ==============================================================================
# Multi-stage production Dockerfile for Google ADK Agent (Cloud Run / VPS)
# ==============================================================================

FROM python:3.12-slim-bookworm AS builder

WORKDIR /build

COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=120 --retries 5 --user -r requirements.txt

FROM python:3.12-slim-bookworm AS runtime

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8080 \
    PATH="/home/appuser/.local/bin:${PATH}"

ARG USER_ID=1000
ARG GROUP_ID=1000
RUN groupadd -g ${GROUP_ID} appgroup && useradd -u ${USER_ID} -g appgroup -d /home/appuser -m appuser

COPY --from=builder /root/.local /home/appuser/.local
RUN chown -R appuser:appgroup /home/appuser/.local

COPY DESIGN_SPEC.md .
COPY app/ ./app/

RUN chown -R appuser:appgroup /app

USER appuser

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/list-apps')" || exit 1

CMD ["adk", "api_server", "--host", "0.0.0.0", "--port", "8080", "."]
