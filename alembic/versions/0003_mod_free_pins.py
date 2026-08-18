"""add moderator free pins setting

Revision ID: 0003_mod_free_pins
Revises: 0002_note_stream_offsets
Create Date: 2026-08-17
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = '0003_mod_free_pins'
down_revision = '0002_note_stream_offsets'
branch_labels = None
depends_on = None

def _has_column(table: str, column: str) -> bool:
    bind = op.get_bind()
    return column in {c['name'] for c in inspect(bind).get_columns(table)}

def upgrade():
    with op.batch_alter_table('channel_settings') as batch:
        if not _has_column('channel_settings', 'mod_free_pins_enabled'):
            batch.add_column(sa.Column('mod_free_pins_enabled', sa.Boolean(), nullable=False, server_default=sa.true()))

def downgrade():
    with op.batch_alter_table('channel_settings') as batch:
        if _has_column('channel_settings', 'mod_free_pins_enabled'):
            batch.drop_column('mod_free_pins_enabled')
