FROM node:22-alpine AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.13-alpine
WORKDIR /app
COPY app.py schema.sql ./
COPY --from=web /web/dist ./web/dist
RUN adduser -D -u 10001 bank && mkdir /data && chown bank /data
USER bank
ENV DATA_DIR=/data PORT=8000 PYTHONUNBUFFERED=1
VOLUME /data
EXPOSE 8000
HEALTHCHECK CMD wget -qO- http://127.0.0.1:8000/healthz || exit 1
CMD ["python", "app.py", "serve"]
