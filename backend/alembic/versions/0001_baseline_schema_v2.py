"""Baseline: the schema already exists (created by db/schema_v2.sql).

Revision ID: 0001_baseline
Revises:
"""
revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Nothing to do: db/schema_v2.sql created all tables. Later changes go in new files, for example:
    #   op.execute("ALTER TABLE universities ADD COLUMN ...")
    pass


def downgrade() -> None:
    pass
