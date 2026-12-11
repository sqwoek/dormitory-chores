"""create tables

Revision ID: 0001
Revises: 
Create Date: 2026-12-11 11:33:49.854732
"""
from alembic import op
import sqlalchemy as sa


revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('rooms',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('join_code', sa.String(length=8), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_rooms')),
    sa.UniqueConstraint('join_code', name=op.f('uq_rooms_join_code'))
    )
    op.create_table('users',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('email', name=op.f('uq_users_email'))
    )
    op.create_table('memberships',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('room_id', sa.Integer(), nullable=False),
    sa.Column('role', sa.String(length=10), nullable=False),
    sa.Column('joined_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("role IN ('manager', 'member')", name=op.f('ck_memberships_role_valid')),
    sa.ForeignKeyConstraint(['room_id'], ['rooms.id'], name=op.f('fk_memberships_room_id_rooms'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_memberships_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_memberships')),
    sa.UniqueConstraint('user_id', 'room_id', name=op.f('uq_memberships_user_id_room_id'))
    )
    op.create_index(op.f('ix_memberships_room_id'), 'memberships', ['room_id'], unique=False)
    op.create_table('chores',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('room_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=150), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('assignee_id', sa.Integer(), nullable=True),
    sa.Column('created_by_id', sa.Integer(), nullable=False),
    sa.Column('is_completed', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('NOT is_completed OR assignee_id IS NOT NULL', name=op.f('ck_chores_completed_has_assignee')),
    sa.CheckConstraint('is_completed = (completed_at IS NOT NULL)', name=op.f('ck_chores_completed_at_matches')),
    sa.CheckConstraint('length(trim(title)) > 0', name=op.f('ck_chores_title_not_blank')),
    sa.ForeignKeyConstraint(['assignee_id', 'room_id'], ['memberships.user_id', 'memberships.room_id'], name='fk_chores_assignee_membership'),
    sa.ForeignKeyConstraint(['created_by_id'], ['users.id'], name=op.f('fk_chores_created_by_id_users')),
    sa.ForeignKeyConstraint(['room_id'], ['rooms.id'], name=op.f('fk_chores_room_id_rooms'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_chores'))
    )
    op.create_index(op.f('ix_chores_assignee_id'), 'chores', ['assignee_id'], unique=False)
    op.create_index(op.f('ix_chores_room_id'), 'chores', ['room_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_chores_room_id'), table_name='chores')
    op.drop_index(op.f('ix_chores_assignee_id'), table_name='chores')
    op.drop_table('chores')
    op.drop_index(op.f('ix_memberships_room_id'), table_name='memberships')
    op.drop_table('memberships')
    op.drop_table('users')
    op.drop_table('rooms')
