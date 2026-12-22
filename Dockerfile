# syntax=docker/dockerfile:1
FROM node:24-bookworm-slim AS client
WORKDIR /src
COPY frontend/package*.json ./
RUN --mount=type=secret,id=ca,target=/run/secrets/ca,required=false \
    if [ -s /run/secrets/ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/ca; fi && npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app/backend
COPY backend/requirements.txt .
RUN --mount=type=secret,id=ca,target=/run/secrets/ca,required=false \
    if [ -s /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi && \
    python -m pip install --disable-pip-version-check --no-cache-dir -r requirements.txt && \
    useradd --uid 10001 --create-home app && chown app:app /app/backend
COPY --chown=app:app backend/ ./
COPY --chown=app:app --from=client /src/dist /app/frontend/dist
COPY --chown=app:app scripts/entrypoint.sh /app/entrypoint.sh
USER app
EXPOSE 8000
CMD ["sh","/app/entrypoint.sh"]
