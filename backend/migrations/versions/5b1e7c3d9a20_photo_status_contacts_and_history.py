"""Photo processing status, EXIF metadata, face confidence, person contacts, richer delivery log

Revision ID: 5b1e7c3d9a20
Revises: 01738e19f15b
Create Date: 2026-12-17 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = '5b1e7c3d9a20'
down_revision = '01738e19f15b'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('photos', schema=None) as batch_op:
        batch_op.alter_column('filename', existing_type=sa.String(length=100), type_=sa.String(length=255))
        batch_op.alter_column('filepath', existing_type=sa.String(length=200), type_=sa.String(length=500))
        batch_op.add_column(sa.Column('original_name', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('taken_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('width', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('height', sa.Integer(), nullable=True))
        # Photos uploaded before this migration were processed synchronously (or not at all);
        # mark them done so the UI does not show them as stuck.
        batch_op.add_column(sa.Column('status', sa.String(length=20), nullable=False, server_default='done'))
        batch_op.add_column(sa.Column('error', sa.Text(), nullable=True))
        batch_op.create_index(batch_op.f('ix_photos_taken_at'), ['taken_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_photos_user_id'), ['user_id'], unique=False)

    with op.batch_alter_table('faces', schema=None) as batch_op:
        batch_op.add_column(sa.Column('confidence', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('match_score', sa.Float(), nullable=True))
        batch_op.create_index(batch_op.f('ix_faces_photo_id'), ['photo_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_faces_person_id'), ['person_id'], unique=False)

    with op.batch_alter_table('people', schema=None) as batch_op:
        batch_op.add_column(sa.Column('email', sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column('phone', sa.String(length=30), nullable=True))
        batch_op.create_index(batch_op.f('ix_people_user_id'), ['user_id'], unique=False)

    with op.batch_alter_table('delivery_history', schema=None) as batch_op:
        batch_op.alter_column('photo_id', existing_type=sa.Integer(), nullable=True)
        batch_op.alter_column('recipient', existing_type=sa.String(length=100), type_=sa.String(length=120))
        batch_op.add_column(sa.Column('photo_name', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('detail', sa.Text(), nullable=True))
        batch_op.create_index(batch_op.f('ix_delivery_history_user_id'), ['user_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_delivery_history_timestamp'), ['timestamp'], unique=False)


def downgrade():
    with op.batch_alter_table('delivery_history', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_delivery_history_timestamp'))
        batch_op.drop_index(batch_op.f('ix_delivery_history_user_id'))
        batch_op.drop_column('detail')
        batch_op.drop_column('photo_name')
        batch_op.alter_column('recipient', existing_type=sa.String(length=120), type_=sa.String(length=100))

    with op.batch_alter_table('people', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_people_user_id'))
        batch_op.drop_column('phone')
        batch_op.drop_column('email')

    with op.batch_alter_table('faces', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_faces_person_id'))
        batch_op.drop_index(batch_op.f('ix_faces_photo_id'))
        batch_op.drop_column('match_score')
        batch_op.drop_column('confidence')

    with op.batch_alter_table('photos', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_photos_user_id'))
        batch_op.drop_index(batch_op.f('ix_photos_taken_at'))
        batch_op.drop_column('error')
        batch_op.drop_column('status')
        batch_op.drop_column('height')
        batch_op.drop_column('width')
        batch_op.drop_column('taken_at')
        batch_op.drop_column('original_name')
        batch_op.alter_column('filepath', existing_type=sa.String(length=500), type_=sa.String(length=200))
        batch_op.alter_column('filename', existing_type=sa.String(length=255), type_=sa.String(length=100))
