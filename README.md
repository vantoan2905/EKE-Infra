# EKE-Infra

Independent PostgreSQL development service for EKE Ops. This project owns the PostgreSQL container, persistent volume and one-time development database initialization. It owns the application schema, Alembic migrations and synthetic development fixtures.

```sh
cp .env.example .env
docker compose up -d
```

The service creates the Docker network named by `DATABASE_NETWORK_NAME`; the backend joins that network and must use the same name. Set matching database credentials and database name in the backend connection URL. Start this service and wait for `migrate` to finish successfully before starting the backend. The root EKE-Ops Compose project coordinates that dependency automatically.

The default volume name `eke-ops_postgres_data` preserves the previous backend Compose data. The published PostgreSQL address comes from `POSTGRES_BIND_ADDRESS` and `POSTGRES_PORT`. Use `POSTGRES_INTERNAL_HOST` and `POSTGRES_CONTAINER_PORT` for connections on the Docker network, including `DATABASE_MIGRATION_URL` and the API's `COMPOSE_DATABASE_URL`. Existing volumes retain their original PostgreSQL credentials; editing `.env` does not change them. Do not run the previous backend database Compose service at the same time.

If the development database is absent and a legacy `eke_ops` database exists, `db-init` copies it once; it does not synchronize subsequent changes. Stop writers to the old database during the copy. If the target already exists it is never replaced. Back up important data before migration. Initialization is for local development, not a backup or production migration strategy.

To stop the standalone database without deleting its volume, run `docker compose down` after stopping dependent services. Compose runs `migrate` after database initialization. It applies Alembic migrations before the API starts in the combined stack. Set `DATABASE_MIGRATION_URL` to a SQLAlchemy PostgreSQL URL with credentials matching this service; `postgres` is its container hostname.

For migrations outside Compose, install Python 3.12 and dependencies from `requirements.txt`, set `DATABASE_URL` to a PostgreSQL URL reachable from the host, and run `alembic upgrade head` from this directory. The `mock_data` directory contains synthetic fixtures and seeding scripts. Do not use development credentials or fixtures for production.

## OCR images

The `0008_ocr_images` migration adds storage for images extracted by the OCR API.
The existing PostgreSQL volume persists the image bytes across restarts. The
server serves each image through an authenticated, account-scoped API route.
Removing an account also removes the OCR images it owns.

## Document library schema

Migrations `0009_document_access`, `0010_document_versions` and `0011_ocr_runs`
add explicit access grants, version-scoped document chunks, binary artifacts,
durable ingestion jobs and account-owned OCR drafts. Existing documents and
chunks are backfilled into published legacy versions with their existing access
metadata. The synthetic fixture seeds legacy published versions and an
organization administrator identity for local membership administration.

## Experiment schema

Migration `0012_experiment_runs` adds the fields needed for reproducible runs. Experiments
get an owning organization, a name and a creator, and configurations get JSON
`options`, such as the answer mode. Runs record the dataset version and checksum,
a configuration snapshot, the code version, summary metrics, an error, and
timestamps. Their status is limited to `illustrative`, `queued`, `running`,
`succeeded` and `failed`. Each case result stores its metrics, access-violation
chunk IDs, abstention and error. The fixture adds keyword configurations and dense and
hybrid configurations with and without a `dense_min_score` floor.

## Background runs and traces

Migration `0013_background_runs_and_traces` adds `attempts` and `lease_until` to
`experiment_runs` and a partial index for the worker's queue. The table then
serves as the run queue. It also adds `traces`, one row per search, chat or agent
request: identifiers, measurements and chunk IDs, but no document text. Traces
are removed with their user or organization.

## ERP schema

Migration `0014_erp_core` adds the ERP tables, all scoped by organization:

- `erp_companies`, `erp_accounts` (the chart of accounts, with a `role` for each default account) and `erp_warehouses`
- `erp_parties` (customers and suppliers) and `erp_items`
- `erp_documents` and `erp_document_lines`, shared by every document type
- `erp_gl_entries`, `erp_stock_ledger_entries` and `erp_bins`, which hold current stock and value
- `erp_naming_series`

Ledger rows are never deleted when a document is cancelled. The cancellation
adds mirror rows, and both the originals and the mirrors are marked
`is_cancelled`. Foreign keys keep masters, warehouses and accounts from being
deleted while documents refer to them.

The optional `compose.qdrant.yaml` overlay provides Qdrant for dense and hybrid
search. From the workspace root, run
`docker compose -f compose.yaml -f EKE-Infra/compose.qdrant.yaml up --build`.
Qdrant binds to `127.0.0.1:6333` by default. Its collections are projections:
rebuild them from PostgreSQL with `uv run eke-ops-index` in EKE-Server.

The optional `compose.graph.yaml` overlay provides Neo4j. From the workspace root,
set `NEO4J_PASSWORD` in the shell environment and start Compose with the overlay.
The API connects over the project network. PostgreSQL remains the canonical
source for document evidence and authorization.
