FROM node:22-bookworm-slim AS node-runtime

FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/backend
WORKDIR /app

COPY --from=node-runtime /usr/local/bin/node /usr/local/bin/node

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10001 --create-home app \
    && mkdir -p /data/media \
    && chmod 700 /data /data/media \
    && chown -R app:app /app /data

COPY backend/requirements-runtime.txt /app/backend/requirements-runtime.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r /app/backend/requirements-runtime.txt

COPY backend/app /app/backend/app
RUN chown -R app:app /app/backend

USER app
EXPOSE 8000
CMD ["sh", "-c", "python -m app.worker & exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
