"""Record reproducible experiment runs, per-case metrics and access violations."""

from alembic import op

revision = "0012_experiment_runs"
down_revision = "0011_ocr_runs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE eke_dev.experiments
            ADD COLUMN name text NOT NULL DEFAULT '',
            ADD COLUMN organization_id text REFERENCES eke_dev.organizations(id),
            ADD COLUMN created_by_user_id text REFERENCES eke_dev.users(id),
            ADD COLUMN created_at timestamptz NOT NULL DEFAULT now();
        UPDATE eke_dev.experiments AS e
           SET organization_id = d.organization_id, name = e.id
          FROM eke_dev.evaluation_datasets AS d
         WHERE d.id = e.dataset_id;
        ALTER TABLE eke_dev.experiments ALTER COLUMN organization_id SET NOT NULL;

        ALTER TABLE eke_dev.experiment_configurations
            ADD COLUMN options jsonb NOT NULL DEFAULT '{}'::jsonb;

        ALTER TABLE eke_dev.experiment_runs
            ADD COLUMN dataset_version integer CHECK (dataset_version > 0),
            ADD COLUMN dataset_checksum text NOT NULL DEFAULT '',
            ADD COLUMN configuration jsonb NOT NULL DEFAULT '{}'::jsonb,
            ADD COLUMN code_version text NOT NULL DEFAULT '',
            ADD COLUMN created_by_user_id text REFERENCES eke_dev.users(id),
            ADD COLUMN metrics jsonb NOT NULL DEFAULT '{}'::jsonb,
            ADD COLUMN error text,
            ADD COLUMN created_at timestamptz NOT NULL DEFAULT now(),
            ADD COLUMN started_at timestamptz,
            ADD COLUMN finished_at timestamptz,
            ADD CONSTRAINT experiment_runs_status_check
                CHECK (status IN ('illustrative','queued','running','succeeded','failed'));
        UPDATE eke_dev.experiment_runs AS r
           SET dataset_version = e.dataset_version
          FROM eke_dev.experiments AS e
         WHERE e.id = r.experiment_id;
        ALTER TABLE eke_dev.experiment_runs ALTER COLUMN dataset_version SET NOT NULL;
        CREATE INDEX experiment_runs_experiment_idx
            ON eke_dev.experiment_runs(experiment_id, created_at);

        ALTER TABLE eke_dev.experiment_results
            ADD COLUMN metrics jsonb NOT NULL DEFAULT '{}'::jsonb,
            ADD COLUMN access_violation_chunk_ids text[] NOT NULL DEFAULT '{}',
            ADD COLUMN abstained boolean NOT NULL DEFAULT false,
            ADD COLUMN error text;
    """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE eke_dev.experiment_results
            DROP COLUMN error,
            DROP COLUMN abstained,
            DROP COLUMN access_violation_chunk_ids,
            DROP COLUMN metrics;
        DROP INDEX eke_dev.experiment_runs_experiment_idx;
        ALTER TABLE eke_dev.experiment_runs
            DROP CONSTRAINT experiment_runs_status_check,
            DROP COLUMN finished_at,
            DROP COLUMN started_at,
            DROP COLUMN created_at,
            DROP COLUMN error,
            DROP COLUMN metrics,
            DROP COLUMN created_by_user_id,
            DROP COLUMN code_version,
            DROP COLUMN configuration,
            DROP COLUMN dataset_checksum,
            DROP COLUMN dataset_version;
        ALTER TABLE eke_dev.experiment_configurations DROP COLUMN options;
        ALTER TABLE eke_dev.experiments
            DROP COLUMN created_at,
            DROP COLUMN created_by_user_id,
            DROP COLUMN organization_id,
            DROP COLUMN name;
    """)
