# DAC web

![DAC logo](./dac-frontend/src/assets/logo.png)

[DAC](http://github.com/miziper/dac.git) web version, which enables data processing via web browser with DAC frame way of working.

## Introduction

![DAC web screenshot](./doc/images/screenshot.png)

DAC web is a browser-based data analysis application built on the [DAC](http://github.com/miziper/dac.git) framework. Users create analysis sessions, configure data and action nodes in contexts, run actions, and visualize results via interactive matplotlib charts — all without leaving the browser.

## Features

- **Project management** — create, save, load, publish and share analysis projects; project history is tracked by creator signature with automatic inheritance on modification
- **Session isolation** — every analysis runs in its own subprocess, identified by UUID and proxied through the backend
- **Context / data / action nodes** — full CRUD over the DAC node model, with a YAML editor for configuration
- **Scenario system** — switch between scenarios that define available context types, action types and quick actions
- **Visualization** — matplotlib WebAgg integration renders interactive plots in the browser
- **Import / export** — export project configs and import them back, with a two-phase preview that proposes action replacements for review
- **Optional authentication** — Keycloak-based login (JWT); degrades gracefully when disabled
- **Dual storage** — PostgreSQL or flat JSON files, controlled by `DBSTORE`
- **RDB catalog links** — create a unified Source Item in RDB, then link it from the project; RDB fills in `dac_web.project`. Only the link identity (provider, id, URL) is stored — status is never cached. The project list refreshes linked statuses on read (short in-process cache); when RDB is unreachable the link shows `state unavailable`, the project is read-only, and unlink is rejected; Save As remains available and does not inherit the link
- **RDB result push** — `Push data to RDB` action converts `TimeData`/`FreqDomainData` to `Tabular.v00` and appends it to an RDB item; frozen items reject pushes

## Architecture

```
Browser (SPA) ──→ FastAPI backend (:8000) ──→ per-session subprocess (random port)
                          │                           │
                    PostgreSQL / JSON files      matplotlib WebAgg
```

- **Frontend**: Svelte 5 SPA (`dac-frontend/`), served as static files by FastAPI in production
- **Backend**: FastAPI (`backend/`) manages sessions and proxies `/app/*` to the session subprocesses
- **Sessions**: each analysis session is a Python subprocess (`dac_web.app.entry`), isolated by UUID

## Requirements

- Python 3.12+
- Node.js 22+ with pnpm (frontend build only)
- Docker or Podman (container deployment)
- PostgreSQL 18+ (optional; falls back to file storage when unavailable)

## Deploy

To use the application, pack the backend and frontend into a container image with `docker` or `podman`.

```bash
podman build -t dac_web .
```

The default container image is also available at <https://hub.docker.com/r/miziper/dac_web>.

```bash
podman pull docker.io/miziper/dac_web
```

### Command to setup

```bash
podman run -p 8000:8000 dac_web
```

### Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DBSTORE` | `false` | `true` to use PostgreSQL, `false` for flat JSON files |
| `POSTGRES_HOST` | `localhost` | PostgreSQL host |
| `POSTGRES_PORT` | `5432` | PostgreSQL port |
| `POSTGRES_DB` | `dac` | PostgreSQL database name |
| `POSTGRES_USER` | `postgres` | PostgreSQL user |
| `POSTGRES_PASSWORD` | `password` | PostgreSQL password |
| `KEYCLOAK_URL` | `` | Keycloak server URL (enables auth when set with realm/client) |
| `KEYCLOAK_URL_PUBLIC` | `` | Public Keycloak URL for the frontend (defaults to `KEYCLOAK_URL`) |
| `KEYCLOAK_REALM` | `` | Keycloak realm |
| `KEYCLOAK_CLIENT_ID` | `` | Keycloak client ID |
| `KEYCLOAK_CLIENT_SECRET` | `` | Keycloak client secret |
| `ADMIN_ROLE` | `tap:admin` | Keycloak role required for admin access |
| `EXTERNAL_SYSTEM` | `rdb` | External catalog/process system (`rdb`; WindChill planned) |
| `EXTERNAL_SYSTEM_URL` | `http://localhost:8030` | External system API base URL |
| `EXTERNAL_SYSTEM_UI_URL` | `http://localhost:5130` | External system browser URL |
| `EXTERNAL_FROZEN_STATUSES` | `pending_review,published,archived` | External statuses that lock the project |
| `PUBLIC_BASE_URL` | `http://localhost:5131` | Public URL written into RDB source links |
| `FRONTEND_DIST` | `/app/frontend-dist` | Directory containing the built frontend |
| `PROJECT_DIR` | `/app/storage/projects` | Active project files (file storage) |
| `PROJECT_SAVE_DIR` | `/app/storage/projects_save` | Published/shared projects (file storage) |
| `SCENARIO_DIR` | `dac_web/scenarios` | Directory containing scenario definitions (inherits the shared DAC base scenario) |
| `LOG_DIR` | `/app/storage/logs` | Session output logs |
| `APP_LOG_ON` | `1` | Capture session subprocess stdout/stderr on termination |

For local development and the container defaults, Keycloak uses realm `master` and client ID `miz`. Authentication stays disabled while `KEYCLOAK_URL` is empty.

### Storage structure

With file storage (`DBSTORE=false`), analysis settings are stored under:

```
storage/
├── projects/       # active project .json files
├── projects_save/  # published/shared projects
└── logs/           # session output logs
```

With PostgreSQL (`DBSTORE=true`), projects live in the `nodes` table, with `histories` tracking the inheritance chain. The old `publishes` table is deprecated; publication/status metadata now lives in the linked external system (RDB). The idempotent schema (`dac_web/db/schema.sql`) is applied automatically on startup; no manual PostgreSQL init script is required.

Downstream applications reusing the library can apply the same schema to their database connection:

```python
from dac_web.db.schema import ensure_schema

async with pool.acquire() as conn:
    await ensure_schema(conn)
```

`SCHEMA_PATH` and `schema_sql()` are also exported from `dac_web.db.schema`; the SQL file is included in the built Python package.

## Development

```bash
# Frontend dev server
cd dac-frontend && pnpm dev

# Frontend typecheck
cd dac-frontend && npx svelte-check --tsconfig ./tsconfig.app.json

# Frontend build
cd dac-frontend && pnpm build

# Frontend package tarball (publishes src directly)
cd dac-frontend && pnpm pack

# Backend
cd backend && uv run uvicorn dac_web.main:app --host 0.0.0.0 --port 8000
```

Local VS Code tasks use the fixed development ports PostgreSQL `5431`, backend `8031` and frontend `5131`; the container keeps port `8000` internally.

Downstream Vite dev servers consuming the source-published `@mizip/dac_web` package should add it to `optimizeDeps.exclude` (or set `vitePlugin.prebundleSvelteLibraries: false` in `svelte.config.js`) so `vite-plugin-svelte` does not prebundle its `.svelte.ts` rune modules without TypeScript preprocessing.

## License

Apache-2.0. See the backend package metadata (`backend/pyproject.toml`) for details.
