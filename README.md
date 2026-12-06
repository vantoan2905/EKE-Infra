# EKE-DB

Independent PostgreSQL development service for EKE Ops. This project owns the PostgreSQL container, persistent volume and one-time development database initialization. The backend owns its application schema and Alembic migrations.

```sh
cp .env.example .env
docker compose up -d
```

The service creates the Docker network named by `DATABASE_NETWORK_NAME`; the backend joins that network and must use the same name. Set matching database credentials and database name in the backend connection URL. Start this service and wait for `db-init` to finish successfully before starting the backend. The root EKE-Ops Compose project coordinates that dependency automatically.

The default volume name `eke-ops_postgres_data` preserves the previous backend Compose data. PostgreSQL is bound to localhost port 5433 by default. Existing volumes retain their original PostgreSQL credentials; editing `.env` does not change them. Do not run the previous backend database Compose service at the same time.

If the development database is absent and a legacy `eke_ops` database exists, `db-init` copies it once; it does not synchronize subsequent changes. Stop writers to the old database during the copy. If the target already exists it is never replaced. Back up important data before migration. Initialization is for local development, not a backup or production migration strategy.

To stop the standalone database without deleting its volume, run `docker compose down` after stopping dependent services. Application migrations run separately in the backend; the API Compose service applies them before starting.
