FROM node:26-bookworm-slim AS views

WORKDIR /views

COPY views/package.json views/package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY views ./
RUN npm run build

FROM python:3.13-slim-bookworm

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY service_builder service_builder
COPY scripts scripts
COPY --from=views /views/dist/schema-ui.html /views/dist/steering-progress.html views/dist/
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["python", "-m", "service_builder"]
