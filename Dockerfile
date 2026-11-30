FROM node:22-alpine AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    CHECKBACK_ENV=deployment CHECKBACK_PUBLIC_DEMO=1 TELSTRA_MODE=mock \
    CHECKBACK_DB=/tmp/checkback-demo.db PORT=8000
WORKDIR /app
COPY backend/requirements-lock.txt ./requirements-lock.txt
RUN pip install --no-cache-dir -r requirements-lock.txt \
    && useradd --create-home --uid 10001 checkback
COPY --chown=checkback:checkback backend/app ./backend/app
COPY --chown=checkback:checkback docs/submission ./docs/submission
COPY --chown=checkback:checkback --from=frontend /build/dist ./frontend/dist
USER checkback
WORKDIR /app/backend
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/api/health' % os.environ.get('PORT', '8000'), timeout=3)"
# Hosts such as Render pass the port in $PORT; locally it defaults to 8000.
CMD ["sh", "-c", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --no-proxy-headers"]
