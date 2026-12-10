FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/src ./src
COPY frontend/public ./public
COPY frontend/index.html frontend/tsconfig*.json frontend/vite.config.ts ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/main.py ./
COPY backend/resolveai ./resolveai
COPY --from=web /web/dist /app/frontend/dist
CMD ["sh", "-c", "exec waitress-serve --listen=0.0.0.0:${PORT:-8000} main:app"]
