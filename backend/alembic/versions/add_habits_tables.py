"""Add habits and habit_days so habits survive restarts, one list per install

Revision ID: add_habits_tables
Revises: add_free_ai_claims
Create Date: 2026-12-12
"""
from alembic import op

revision = "add_habits_tables"
down_revision = "add_free_ai_claims"
branch_labels = None
depends_on = None


def upgrade():
    # IF NOT EXISTS keeps this idempotent, like the migrations before it.
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS habits (
            id SERIAL PRIMARY KEY,
            owner_id VARCHAR(100) NOT NULL,
            name VARCHAR(120) NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            category VARCHAR(40) NOT NULL,
            created_at TIMESTAMP NOT NULL DEFAULT NOW()
        )
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS idx_habits_owner ON habits (owner_id)")
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS habit_days (
            id SERIAL PRIMARY KEY,
            habit_id INTEGER NOT NULL REFERENCES habits (id) ON DELETE CASCADE,
            day VARCHAR(10) NOT NULL,
            completed BOOLEAN NOT NULL DEFAULT TRUE,
            notes TEXT,
            logged_at TIMESTAMP NOT NULL DEFAULT NOW()
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_habit_days_habit_day "
        "ON habit_days (habit_id, day)"
    )


def downgrade():
    op.execute("DROP TABLE IF EXISTS habit_days")
    op.execute("DROP TABLE IF EXISTS habits")
