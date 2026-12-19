"""Add per-document restricted access grants."""

from alembic import op

revision = "0009_document_access"
down_revision = "0008_ocr_images"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE eke_dev.documents
            ADD COLUMN restricted_access boolean NOT NULL DEFAULT false;
        CREATE TABLE eke_dev.document_access_grants (
            document_id text NOT NULL REFERENCES eke_dev.documents(id) ON DELETE CASCADE,
            user_id text NOT NULL REFERENCES eke_dev.users(id) ON DELETE CASCADE,
            PRIMARY KEY (document_id, user_id)
        );
        CREATE INDEX document_access_grants_user_idx
            ON eke_dev.document_access_grants(user_id);
    """)


def downgrade() -> None:
    op.execute("DROP TABLE eke_dev.document_access_grants")
    op.execute("ALTER TABLE eke_dev.documents DROP COLUMN restricted_access")
