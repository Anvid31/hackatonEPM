# syntax=docker/dockerfile:1.7
# =============================================================================
# EPM Smart Energy · ICE — Imagen multi-stage
#   Stage 1 (frontend): compila la SPA React + TypeScript + Vite
#   Stage 2 (runtime):  Python 3.11 slim con FastAPI + pipeline analítico
# Los datos confidenciales (datos/) NUNCA se copian a la imagen: se montan como volumen.
# =============================================================================

# ---------- Stage 1: build del frontend ----------
FROM node:22-alpine AS frontend
WORKDIR /build/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY frontend/ ./
RUN npm run build


# ---------- Stage 2: runtime Python ----------
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app/src \
    DATA_DIR=/app/datos \
    OUTPUT_DIR=/app/outputs \
    HOST=0.0.0.0 \
    PORT=8000

WORKDIR /app

COPY requirements-prod.txt ./
RUN pip install -r requirements-prod.txt

# Código fuente y catálogo de portafolio (no contiene datos de clientes)
COPY src/ ./src/
COPY portafolio.csv ./portafolio.csv
COPY --from=frontend /build/frontend/dist ./frontend/dist

# Usuario sin privilegios + carpetas de datos/salidas
RUN useradd --create-home --uid 1000 epm \
    && mkdir -p /app/datos /app/outputs \
    && chown -R epm:epm /app
USER epm

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status == 200 else 1)"

ENTRYPOINT ["python", "-m", "epm_ice.cli"]
CMD ["start"]
