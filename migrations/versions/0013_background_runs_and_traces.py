"""Queue experiment runs for the worker and record request traces."""

from alembic import op

revision = "0013_background_runs_and_traces"
down_revision = "0012_experiment_runs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE eke_dev.experiment_runs
            ADD COLUMN attempts integer NOT NULL DEFAULT 0,
            ADD COLUMN lease_until timestamptz;
        CREATE INDEX experiment_runs_queue_idx
            ON eke_dev.experiment_runs(created_at) WHERE status = 'queued';

        CREATE TABLE eke_dev.traces (
            id text PRIMARY KEY,
            organization_id text NOT NULL REFERENCES eke_dev.organizations(id) ON DELETE CASCADE,
            user_id text NOT NULL REFERENCES eke_dev.users(id) ON DELETE CASCADE,
            kind text NOT NULL CHECK (kind IN ('search','chat','agent')),
            status text NOT NULL CHECK (status IN ('ok','denied','error')),
            question text NOT NULL DEFAULT '',
            retriever text,
            answer_mode text,
            terminated text,
            error text,
            latency_ms integer NOT NULL CHECK (latency_ms >= 0),
            input_tokens integer NOT NULL DEFAULT 0 CHECK (input_tokens >= 0),
            output_tokens integer NOT NULL DEFAULT 0 CHECK (output_tokens >= 0),
            chunk_ids text[] NOT NULL DEFAULT '{}',
            cited_chunk_ids text[] NOT NULL DEFAULT '{}',
            steps jsonb NOT NULL DEFAULT '[]'::jsonb,
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX traces_organization_idx ON eke_dev.traces(organization_id, created_at DESC);
        CREATE INDEX traces_user_idx ON eke_dev.traces(user_id, created_at DESC);
    """)


def downgrade() -> None:
    op.execute("""
        DROP TABLE eke_dev.traces;
        DROP INDEX eke_dev.experiment_runs_queue_idx;
        ALTER TABLE eke_dev.experiment_runs DROP COLUMN lease_until, DROP COLUMN attempts;
    """)
