"""add note stream offsets

Revision ID: 0002_note_stream_offsets
Revises: 0001_initial
Create Date: 2026-08-17
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = '0002_note_stream_offsets'
down_revision = '0001_initial'
branch_labels = None
depends_on = None

def _has_column(table: str, column: str) -> bool:
    bind = op.get_bind()
    return column in {c['name'] for c in inspect(bind).get_columns(table)}

def upgrade():
    with op.batch_alter_table('notes') as batch:
        if not _has_column('notes', 'stream_offset_seconds'):
            batch.add_column(sa.Column('stream_offset_seconds', sa.Integer(), nullable=True))
        if not _has_column('notes', 'stream_timestamp_label'):
            batch.add_column(sa.Column('stream_timestamp_label', sa.String(), nullable=True))
        if not _has_column('notes', 'vod_url'):
            batch.add_column(sa.Column('vod_url', sa.String(), nullable=True))

def downgrade():
    with op.batch_alter_table('notes') as batch:
        if _has_column('notes', 'vod_url'):
            batch.drop_column('vod_url')
        if _has_column('notes', 'stream_timestamp_label'):
            batch.drop_column('stream_timestamp_label')
        if _has_column('notes', 'stream_offset_seconds'):
            batch.drop_column('stream_offset_seconds')
