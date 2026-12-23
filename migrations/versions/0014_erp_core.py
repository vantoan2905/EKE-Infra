"""Add the ERP core: companies, chart of accounts, masters, documents and ledgers."""

from alembic import op

revision = "0014_erp_core"
down_revision = "0013_background_runs_and_traces"
branch_labels = None
depends_on = None

DOCTYPES = (
    "'quotation','sales-order','delivery-note','sales-invoice',"
    "'purchase-order','purchase-receipt','purchase-invoice','stock-entry','payment-entry'"
)


def upgrade() -> None:
    op.execute(f"""
        CREATE TABLE eke_dev.erp_companies (
            id text PRIMARY KEY,
            organization_id text NOT NULL REFERENCES eke_dev.organizations(id) ON DELETE CASCADE,
            name text NOT NULL,
            abbr text NOT NULL,
            currency text NOT NULL DEFAULT 'USD',
            default_warehouse_id text,
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (organization_id, name),
            UNIQUE (organization_id, abbr)
        );

        CREATE TABLE eke_dev.erp_accounts (
            id text PRIMARY KEY,
            organization_id text NOT NULL REFERENCES eke_dev.organizations(id) ON DELETE CASCADE,
            company_id text NOT NULL REFERENCES eke_dev.erp_companies(id) ON DELETE CASCADE,
            name text NOT NULL,
            parent_id text REFERENCES eke_dev.erp_accounts(id),
            root_type text NOT NULL
                CHECK (root_type IN ('Asset','Liability','Equity','Income','Expense')),
            account_type text NOT NULL DEFAULT '',
            is_group boolean NOT NULL DEFAULT false,
            role text,
            UNIQUE (company_id, name),
            UNIQUE (company_id, role)
        );

        CREATE TABLE eke_dev.erp_warehouses (
            id text PRIMARY KEY,
            organization_id text NOT NULL REFERENCES eke_dev.organizations(id) ON DELETE CASCADE,
            company_id text NOT NULL REFERENCES eke_dev.erp_companies(id) ON DELETE CASCADE,
            name text NOT NULL,
            disabled boolean NOT NULL DEFAULT false,
            UNIQUE (company_id, name)
        );
        ALTER TABLE eke_dev.erp_companies ADD FOREIGN KEY (default_warehouse_id)
            REFERENCES eke_dev.erp_warehouses(id) ON DELETE SET NULL;

        CREATE TABLE eke_dev.erp_parties (
            id text PRIMARY KEY,
            organization_id text NOT NULL REFERENCES eke_dev.organizations(id) ON DELETE CASCADE,
            party_type text NOT NULL CHECK (party_type IN ('Customer','Supplier')),
            name text NOT NULL,
            party_group text NOT NULL DEFAULT '',
            tax_id text NOT NULL DEFAULT '',
            email text NOT NULL DEFAULT '',
            disabled boolean NOT NULL DEFAULT false,
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (organization_id, party_type, name)
        );

        CREATE TABLE eke_dev.erp_items (
            id text PRIMARY KEY,
            organization_id text NOT NULL REFERENCES eke_dev.organizations(id) ON DELETE CASCADE,
            code text NOT NULL,
            name text NOT NULL,
            item_group text NOT NULL DEFAULT '',
            uom text NOT NULL DEFAULT 'Nos',
            is_stock_item boolean NOT NULL DEFAULT true,
            selling_rate numeric(20,6) NOT NULL DEFAULT 0 CHECK (selling_rate >= 0),
            buying_rate numeric(20,6) NOT NULL DEFAULT 0 CHECK (buying_rate >= 0),
            disabled boolean NOT NULL DEFAULT false,
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (organization_id, code)
        );

        CREATE TABLE eke_dev.erp_naming_series (
            organization_id text NOT NULL REFERENCES eke_dev.organizations(id) ON DELETE CASCADE,
            prefix text NOT NULL,
            current integer NOT NULL CHECK (current > 0),
            PRIMARY KEY (organization_id, prefix)
        );

        CREATE TABLE eke_dev.erp_documents (
            id text PRIMARY KEY,
            organization_id text NOT NULL REFERENCES eke_dev.organizations(id) ON DELETE CASCADE,
            company_id text NOT NULL REFERENCES eke_dev.erp_companies(id) ON DELETE CASCADE,
            doctype text NOT NULL CHECK (doctype IN ({DOCTYPES})),
            name text NOT NULL,
            docstatus smallint NOT NULL DEFAULT 0 CHECK (docstatus IN (0,1,2)),
            status text NOT NULL DEFAULT 'Draft',
            party_type text CHECK (party_type IN ('Customer','Supplier')),
            party_id text REFERENCES eke_dev.erp_parties(id),
            posting_date date NOT NULL,
            due_date date,
            tax_rate numeric(9,4) NOT NULL DEFAULT 0 CHECK (tax_rate >= 0),
            net_total numeric(20,2) NOT NULL DEFAULT 0,
            tax_total numeric(20,2) NOT NULL DEFAULT 0,
            grand_total numeric(20,2) NOT NULL DEFAULT 0,
            outstanding_amount numeric(20,2) NOT NULL DEFAULT 0,
            payment_type text CHECK (payment_type IN ('Receive','Pay')),
            paid_amount numeric(20,2) NOT NULL DEFAULT 0 CHECK (paid_amount >= 0),
            account_id text REFERENCES eke_dev.erp_accounts(id),
            stock_entry_type text CHECK (
                stock_entry_type IN ('Material Receipt','Material Issue','Material Transfer')
            ),
            amended_from text REFERENCES eke_dev.erp_documents(id),
            remarks text NOT NULL DEFAULT '',
            created_by_user_id text,
            created_at timestamptz NOT NULL DEFAULT now(),
            modified_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (organization_id, name)
        );
        CREATE INDEX erp_documents_list_idx
            ON eke_dev.erp_documents(organization_id, doctype, posting_date DESC);
        CREATE INDEX erp_documents_party_idx ON eke_dev.erp_documents(party_id);

        CREATE TABLE eke_dev.erp_document_lines (
            id text PRIMARY KEY,
            document_id text NOT NULL REFERENCES eke_dev.erp_documents(id) ON DELETE CASCADE,
            idx integer NOT NULL CHECK (idx > 0),
            item_id text REFERENCES eke_dev.erp_items(id),
            qty numeric(20,6) NOT NULL DEFAULT 0 CHECK (qty >= 0),
            rate numeric(20,6) NOT NULL DEFAULT 0 CHECK (rate >= 0),
            amount numeric(20,2) NOT NULL DEFAULT 0 CHECK (amount >= 0),
            warehouse_id text REFERENCES eke_dev.erp_warehouses(id),
            target_warehouse_id text REFERENCES eke_dev.erp_warehouses(id),
            source_document_id text REFERENCES eke_dev.erp_documents(id),
            source_line_id text REFERENCES eke_dev.erp_document_lines(id),
            fulfilled_qty numeric(20,6) NOT NULL DEFAULT 0 CHECK (fulfilled_qty >= 0),
            billed_qty numeric(20,6) NOT NULL DEFAULT 0 CHECK (billed_qty >= 0),
            UNIQUE (document_id, idx)
        );
        CREATE INDEX erp_document_lines_source_idx
            ON eke_dev.erp_document_lines(source_document_id);

        CREATE TABLE eke_dev.erp_gl_entries (
            id bigserial PRIMARY KEY,
            organization_id text NOT NULL REFERENCES eke_dev.organizations(id) ON DELETE CASCADE,
            company_id text NOT NULL REFERENCES eke_dev.erp_companies(id) ON DELETE CASCADE,
            account_id text NOT NULL REFERENCES eke_dev.erp_accounts(id),
            posting_date date NOT NULL,
            debit numeric(20,2) NOT NULL DEFAULT 0 CHECK (debit >= 0),
            credit numeric(20,2) NOT NULL DEFAULT 0 CHECK (credit >= 0),
            party_type text,
            party_id text REFERENCES eke_dev.erp_parties(id),
            voucher_type text NOT NULL,
            voucher_id text NOT NULL REFERENCES eke_dev.erp_documents(id) ON DELETE CASCADE,
            against_voucher_id text REFERENCES eke_dev.erp_documents(id),
            is_cancelled boolean NOT NULL DEFAULT false,
            remarks text NOT NULL DEFAULT '',
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX erp_gl_entries_account_idx
            ON eke_dev.erp_gl_entries(company_id, account_id, posting_date);
        CREATE INDEX erp_gl_entries_voucher_idx ON eke_dev.erp_gl_entries(voucher_id);

        CREATE TABLE eke_dev.erp_stock_ledger_entries (
            id bigserial PRIMARY KEY,
            organization_id text NOT NULL REFERENCES eke_dev.organizations(id) ON DELETE CASCADE,
            company_id text NOT NULL REFERENCES eke_dev.erp_companies(id) ON DELETE CASCADE,
            item_id text NOT NULL REFERENCES eke_dev.erp_items(id),
            warehouse_id text NOT NULL REFERENCES eke_dev.erp_warehouses(id),
            posting_date date NOT NULL,
            voucher_type text NOT NULL,
            voucher_id text NOT NULL REFERENCES eke_dev.erp_documents(id) ON DELETE CASCADE,
            voucher_line_id text,
            actual_qty numeric(20,6) NOT NULL,
            qty_after numeric(20,6) NOT NULL,
            incoming_rate numeric(20,6) NOT NULL DEFAULT 0,
            valuation_rate numeric(20,6) NOT NULL,
            stock_value numeric(20,2) NOT NULL,
            stock_value_difference numeric(20,2) NOT NULL,
            is_cancelled boolean NOT NULL DEFAULT false,
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX erp_sle_item_idx
            ON eke_dev.erp_stock_ledger_entries(item_id, warehouse_id, id);
        CREATE INDEX erp_sle_voucher_idx ON eke_dev.erp_stock_ledger_entries(voucher_id);

        CREATE TABLE eke_dev.erp_bins (
            item_id text NOT NULL REFERENCES eke_dev.erp_items(id) ON DELETE CASCADE,
            warehouse_id text NOT NULL REFERENCES eke_dev.erp_warehouses(id) ON DELETE CASCADE,
            organization_id text NOT NULL REFERENCES eke_dev.organizations(id) ON DELETE CASCADE,
            actual_qty numeric(20,6) NOT NULL DEFAULT 0 CHECK (actual_qty >= 0),
            valuation_rate numeric(20,6) NOT NULL DEFAULT 0,
            stock_value numeric(20,2) NOT NULL DEFAULT 0,
            PRIMARY KEY (item_id, warehouse_id)
        );
    """)


def downgrade() -> None:
    op.execute("""
        DROP TABLE eke_dev.erp_bins;
        DROP TABLE eke_dev.erp_stock_ledger_entries;
        DROP TABLE eke_dev.erp_gl_entries;
        DROP TABLE eke_dev.erp_document_lines;
        DROP TABLE eke_dev.erp_documents;
        DROP TABLE eke_dev.erp_naming_series;
        DROP TABLE eke_dev.erp_items;
        DROP TABLE eke_dev.erp_parties;
        ALTER TABLE eke_dev.erp_companies DROP COLUMN default_warehouse_id;
        DROP TABLE eke_dev.erp_warehouses;
        DROP TABLE eke_dev.erp_accounts;
        DROP TABLE eke_dev.erp_companies;
    """)
