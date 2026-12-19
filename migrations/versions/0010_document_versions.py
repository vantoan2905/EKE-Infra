"""Store durable document revisions, source files and processing jobs."""

from alembic import op

revision = "0010_document_versions"
down_revision = "0009_document_access"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE eke_dev.documents
            ADD COLUMN document_type text NOT NULL DEFAULT 'document',
            ADD COLUMN tags text[] NOT NULL DEFAULT '{}',
            ADD COLUMN archived boolean NOT NULL DEFAULT false,
            ADD COLUMN current_version_id text;
        CREATE TABLE eke_dev.document_versions (
            id text PRIMARY KEY,
            document_id text NOT NULL REFERENCES eke_dev.documents(id) ON DELETE CASCADE,
            number integer NOT NULL CHECK (number > 0),
            author_user_id text NOT NULL REFERENCES eke_dev.users(id),
            created_at timestamptz NOT NULL DEFAULT now(),
            parent_id text,
            status text NOT NULL CHECK (status IN ('queued','processing','review','ready','failed')),
            revision integer NOT NULL DEFAULT 0,
            classification text NOT NULL,
            departments text[] NOT NULL DEFAULT '{}',
            projects text[] NOT NULL DEFAULT '{}',
            raw_markdown text NOT NULL DEFAULT '',
            markdown text NOT NULL DEFAULT '',
            source_locations jsonb NOT NULL DEFAULT '[]',
            fields jsonb NOT NULL DEFAULT '[]',
            image_urls jsonb NOT NULL DEFAULT '{}',
            pages integer NOT NULL DEFAULT 0,
            engine text NOT NULL,
            is_mock boolean NOT NULL DEFAULT false,
            source_hash text,
            UNIQUE (document_id, number),
            UNIQUE (document_id, id)
        );
        CREATE TABLE eke_dev.document_artifacts (
            id text PRIMARY KEY,
            version_id text NOT NULL REFERENCES eke_dev.document_versions(id) ON DELETE CASCADE,
            filename text NOT NULL,
            media_type text NOT NULL,
            kind text NOT NULL CHECK (kind IN ('original','image')),
            data bytea NOT NULL
        );
        CREATE INDEX document_artifacts_version_idx ON eke_dev.document_artifacts(version_id);
        CREATE TABLE eke_dev.document_jobs (
            id text PRIMARY KEY,
            version_id text UNIQUE NOT NULL REFERENCES eke_dev.document_versions(id) ON DELETE CASCADE,
            actor_user_id text NOT NULL REFERENCES eke_dev.users(id),
            status text NOT NULL CHECK (status IN ('queued','running','succeeded','failed')),
            attempts integer NOT NULL DEFAULT 0,
            lease_until timestamptz,
            error text,
            extract_fields boolean NOT NULL DEFAULT false,
            review_markdown text
        );
        CREATE INDEX document_jobs_status_idx ON eke_dev.document_jobs(status);
        ALTER TABLE eke_dev.document_chunks
            ADD COLUMN version_id text REFERENCES eke_dev.document_versions(id) ON DELETE CASCADE,
            ADD COLUMN source_locations jsonb NOT NULL DEFAULT '[]';
        CREATE INDEX document_chunks_version_idx ON eke_dev.document_chunks(version_id);
        INSERT INTO eke_dev.document_versions
            (id, document_id, number, author_user_id, status, classification, departments, projects,
             raw_markdown, markdown, engine)
        SELECT d.id || chr(58) || 'v' || d.version, d.id, d.version, d.owner_user_id, 'ready',
            d.classification, d.departments, d.projects, coalesce(c.content,''), coalesce(c.content,''), 'legacy'
        FROM eke_dev.documents d
        LEFT JOIN LATERAL (
            SELECT string_agg(text, E'\n\n' ORDER BY id) AS content
            FROM eke_dev.document_chunks WHERE document_id = d.id
        ) c ON true;
        UPDATE eke_dev.documents SET current_version_id = id || chr(58) || 'v' || version;
        UPDATE eke_dev.document_chunks c SET version_id = d.current_version_id
            FROM eke_dev.documents d WHERE d.id = c.document_id;
    """)


def downgrade() -> None:
    op.execute("""
        DELETE FROM eke_dev.document_chunks c USING eke_dev.documents d
        WHERE c.document_id = d.id AND c.version_id IS DISTINCT FROM d.current_version_id;
        ALTER TABLE eke_dev.document_chunks DROP COLUMN source_locations, DROP COLUMN version_id;
        DROP TABLE eke_dev.document_jobs;
        DROP TABLE eke_dev.document_artifacts;
        DROP TABLE eke_dev.document_versions;
        ALTER TABLE eke_dev.documents DROP COLUMN current_version_id,
            DROP COLUMN archived, DROP COLUMN tags, DROP COLUMN document_type;
    """)
