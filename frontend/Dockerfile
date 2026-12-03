# syntax=docker/dockerfile:1.7
# =============================================================================
# Frontend dedicado: Node 22 + React + TypeScript + Vite (HMR con bind mount)
# =============================================================================
FROM node:22-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY . .

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]
