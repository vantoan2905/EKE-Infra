"""Store account-owned reusable OCR drafts."""

from alembic import op

revision = "0011_ocr_runs"
down_revision = "0010_document_versions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE eke_dev.ocr_runs (
            id text PRIMARY KEY,
            account_id text NOT NULL REFERENCES eke_dev.accounts(id) ON DELETE CASCADE,
            filename text NOT NULL,
            media_type text NOT NULL,
            data bytea NOT NULL,
            sha256 text NOT NULL,
            result jsonb NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX ocr_runs_account_idx ON eke_dev.ocr_runs(account_id, created_at);
    """)


def downgrade() -> None:
    op.execute("DROP TABLE eke_dev.ocr_runs")
