"""Kho kiến thức: bảng kb_articles

Revision ID: a7c3e91d2b40
Revises: fb522781c2c7
Create Date: 2026-12-07 14:30:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'a7c3e91d2b40'
down_revision = 'fb522781c2c7'
branch_labels = None
depends_on = None


def upgrade():
    # Ứng dụng có thể đã tự tạo bảng khi khởi động (db.create_all) – khi đó bỏ qua
    if sa.inspect(op.get_bind()).has_table('kb_articles'):
        return
    op.create_table(
        'kb_articles',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('category_id', sa.Integer(), nullable=True),
        sa.Column('keywords', sa.String(length=400), nullable=True),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('views', sa.Integer(), nullable=False),
        sa.Column('helpful', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('author_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['category_id'], ['categories.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['author_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('kb_articles', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_kb_articles_category_id'), ['category_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_kb_articles_is_active'), ['is_active'], unique=False)


def downgrade():
    with op.batch_alter_table('kb_articles', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_kb_articles_is_active'))
        batch_op.drop_index(batch_op.f('ix_kb_articles_category_id'))
    op.drop_table('kb_articles')
