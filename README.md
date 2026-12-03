# EPM Smart Energy · Índice de Comportamiento Energético (ICE)

Solución integral desarrollada para la **Hackatón Innóvate Grupo EPM 2026**.  
Transforma datos reales de medidores inteligentes AMI, facturación y pagos de 22 hogares (estrato 1–3) en un **Índice de Comportamiento Energético (ICE 0–100)**, desagregación **NILM híbrida 100% coherente**, pronóstico de consumo diario, recomendación de portafolio EPM y un simulador de impacto ante el **Fenómeno de El Niño**.

---

## Arquitectura del Sistema

El proyecto aplica **arquitectura en capas** separando dominio, pipeline analítico, persistencia relacional, API REST y frontend desacoplado:

```text
app_hackaton_epm/
├── src/epm_ice/
│   ├── config.py                  # Configuración centralizada (pesos ICE, rutas, DATABASE_URL)
│   ├── domain/schemas.py          # Contratos tipados con Pydantic v2
│   ├── pipeline/                  # ETL, NILM, ICE, Forecasting (Ridge 30d), El Niño, Recomendador
│   ├── infrastructure/            # SQLAlchemy 2.0 ORM (SQLite local / PostgreSQL-TimescaleDB ready) + Repository Pattern
│   ├── api/                       # FastAPI REST API + OpenAPI (/docs)
│   └── cli.py                     # CLI unificada (`build` / `serve`)
├── frontend/                      # SPA en React 18 + TypeScript + Vite + Plotly.js
│   └── src/components/
│       ├── analyst/               # Rol 1: Analista EPM (Panorama, Red/Forecast, Portafolio & El Niño)
│       └── client/                # Rol 2: Portal Cliente (Ficha imprimible/PDF de cada hogar)
├── notebooks/analisis_ice_epm.ipynb
├── tests/                         # Suite automatizada con pytest + FastAPI TestClient
└── outputs/                       # Resultados agregados (CSV, JSON y SQLite local reconstruible)
```

### Base de Datos y Escalabilidad
- **Desarrollo / Evaluación local:** Persiste automáticamente en **SQLite** (`outputs/epm_ice.db`) mediante **SQLAlchemy 2.0** y el patrón **Repository** (`ICERepository`), sin requerir servicios externos.
- **Producción a escala EPM:** Gracias a la variable de entorno `DATABASE_URL`, la misma capa de persistencia escala directamente a **PostgreSQL / TimescaleDB** para millones de medidores AMI sin reescribir la lógica de negocio.

---

## Instalación y Ejecución Rápida

### 1. Backend (Python 3.11+ · Pipeline + SQLite + FastAPI)

```powershell
# Instalar dependencias
pip install -r requirements.txt

# 1) Ejecutar pipeline completo (ETL -> NILM -> ICE -> Forecast -> El Niño -> SQLite + outputs/)
$env:PYTHONPATH="src"
python -m epm_ice.cli build

# 2) Generar las 22 fichas individuales imprimibles (outputs/fichas/index.html)
python -m epm_ice.cli export-cards

# 3) Levantar la API FastAPI + Frontend compilado en http://127.0.0.1:8000 (Swagger en /docs)
python -m epm_ice.cli serve --reload
```

### 2. Frontend (React + TypeScript + Vite)

```powershell
cd frontend
npm install

# Modo desarrollo (con proxy automático /api -> http://127.0.0.1:8000)
npm run dev

# Build de producción (servido automáticamente por FastAPI en http://127.0.0.1:8000/)
npm run build
```

### 3. Ejecución con Docker (3 Contenedores + Bind Mounts en Tiempo Real)

La arquitectura en [docker-compose.yml](docker-compose.yml) separa completamente los 3 servicios con **bind mounts** y recarga en caliente (`Uvicorn --reload` + `Vite HMR`), manteniendo `datos/` fuera de las imágenes (montado en solo lectura):

- **`epm-ice-db` (`postgres:16-alpine`):** Base de datos PostgreSQL persistente (`pgdata`, puerto `5432`).
- **`epm-ice-backend` (`Dockerfile.backend`):** FastAPI + Pipeline + SQLAlchemy con bind mount `./src:/app/src` (puerto `8000`).
- **`epm-ice-frontend` (`frontend/Dockerfile`):** React + TypeScript + Vite con bind mount `./frontend:/app` y proxy `/api -> http://backend:8000` (puerto `3000`).

```powershell
docker compose up --build
```

Al iniciar por primera vez, el backend inicializa automáticamente PostgreSQL con los 22 hogares, las 23 cuentas de usuario y las 22 fichas:
- **Aplicación Web (React + HMR):** `http://127.0.0.1:3000/`
- **Documentación API (Swagger):** `http://127.0.0.1:8000/docs`
- **Fichas individuales (22 hogares):** `http://127.0.0.1:3000/fichas/`

### 4. Pruebas Automatizadas (`pytest`)

La suite de pruebas utiliza datos sintéticos y una base SQLite temporal, por lo que corre de forma determinista y sin exponer datos confidenciales:

```powershell
pytest
```

---

## Endpoints Principales de la API REST (con Autenticación JWT + RBAC)

La plataforma separa completamente la experiencia de **Analista EPM** y **Cliente Hogar** mediante cuentas individuales almacenadas en la tabla `users` (contraseñas con hash PBKDF2-HMAC-SHA256 y sesiones JWT HS256):

- **Analista EPM:** `analista@epm.com.co` / `epm2026` (acceso a Centro de Mando, los 22 hogares, pronóstico y simulador El Niño).
- **Clientes (22 hogares):** `h01@epm.demo` … `h22@epm.demo` (o código corto `H01`…`H22`) / `hogar2026` (acceso estrictamente aislado a su propio hogar; intentar consultar otro hogar retorna `403 Forbidden`).

| Método | Ruta | Acceso | Descripción |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/login` | Público | Inicia sesión y devuelve token Bearer JWT |
| `GET` | `/api/auth/demo-accounts` | Público | Lista de cuentas demo para evaluación rápida |
| `GET` | `/api/health` | Público | Estado de la API, motor de DB activo y hogares cargados |
| `GET` | `/api/client/me` | Cliente | Portal aislado del hogar autenticado + promedio de vecinos |
| `GET` | `/api/analytics/overview` | Analista | Snapshot completo (22 hogares, estacionalidad, correlaciones, forecast, El Niño y portafolio) |
| `GET` | `/api/households` | Analista | Listado de hogares ordenado por ranking ICE (filtros `arquetipo` y `categoria_ice`) |
| `GET` | `/api/households/{id_service}` | Analista / Dueño | Ficha detallada de un hogar (cliente solo el propio) |
| `POST` | `/api/analytics/el-nino/simulate` | Analista | Simulador dinámico de ahorro en `GWh/año` y `MW` en punta |

Documentación interactiva automática disponible en `http://127.0.0.1:8000/docs`.

---

## Privacidad de Datos y Declaración de Uso de IA (T&C)

- **Confidencialidad:** Los archivos crudos entregados por EPM (`datos/` y `datos-reto.zip`) y la base de datos local (`*.db`) están excluidos explícitamente en `.gitignore`. El repositorio contiene únicamente código fuente, pruebas, documentación y resultados agregados.
- **Uso de IA:** Se utilizó asistencia de IA como copiloto de ingeniería para la refactorización arquitectónica (FastAPI, SQLAlchemy, React/TypeScript), auditoría de calidad de datos (detección de triplicación `3×` en `concepts` y lecturas `va == 0`) y redacción de pruebas unitarias, validando todas las métricas numéricas contra los datos reales del reto.
