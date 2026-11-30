FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --system appgroup \
    && useradd --system --gid appgroup --create-home appuser

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY app /app/app
COPY migrations /app/migrations
COPY data/kural_ai_domain_dataset.json /app/data/kural_ai_domain_dataset.json
COPY data/tnau_icar_verified.json /app/data/tnau_icar_verified.json

# Persistent SQLite storage on Render (mounted at /var/data to avoid
# shadowing the read-only /app/data/kural_ai_domain_dataset.json).
RUN mkdir -p /var/data \
    && chown appuser:appgroup /var/data

RUN chown -R appuser:appgroup /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, sys, urllib.request, json; port=os.environ.get('PORT', '8000'); r=urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health', timeout=4); d=json.loads(r.read().decode()); sys.exit(0 if r.status == 200 and d.get('status') == 'healthy' else 1)"

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
