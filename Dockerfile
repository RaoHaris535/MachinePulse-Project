FROM ghcr.io/astral-sh/uv:0.13.4 AS uv

FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app/src" \
    PORT=8000

WORKDIR /app

COPY --from=uv /uv /uvx /bin/
COPY requirements.txt ./
RUN --mount=type=cache,target=/root/.cache/uv uv venv /app/.venv \
    && uv pip install --python /app/.venv/bin/python --index-strategy unsafe-best-match \
       --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt

COPY src ./src
COPY dvc.lock ./
COPY configs ./configs
COPY examples ./examples
COPY scripts/container-entrypoint.sh ./scripts/container-entrypoint.sh

RUN addgroup --system machinepulse \
    && adduser --system --ingroup machinepulse --home /app machinepulse \
    && mkdir -p /app/data/processed/tabular /app/models/lstm_autoencoder /app/models/baseline \
    && chown -R machinepulse:machinepulse /app/data /app/models

USER machinepulse

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','8000')+'/health', timeout=4)"

CMD ["sh", "scripts/container-entrypoint.sh"]
