"""Store extracted OCR images with their owning accounts."""

from alembic import op

revision = "0008_ocr_images"
down_revision = "0007_account_table_names"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE eke_dev.ocr_images (
            id uuid PRIMARY KEY,
            account_id text NOT NULL REFERENCES eke_dev.accounts(id) ON DELETE CASCADE,
            media_type text NOT NULL CHECK (media_type IN ('image/png', 'image/jpeg', 'image/webp')),
            data bytea NOT NULL
        )
    """)
    op.execute("CREATE INDEX ocr_images_account_id_idx ON eke_dev.ocr_images(account_id)")


def downgrade() -> None:
    op.execute("DROP TABLE eke_dev.ocr_images")
