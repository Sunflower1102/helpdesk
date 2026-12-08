"""Chống dò mật khẩu: users.failed_logins, users.locked_until

Revision ID: b4d2f6a81c35
Revises: a7c3e91d2b40
Create Date: 2026-12-08 10:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'b4d2f6a81c35'
down_revision = 'a7c3e91d2b40'
branch_labels = None
depends_on = None


def upgrade():
    # Ứng dụng có thể đã tự thêm cột khi khởi động – khi đó bỏ qua cột đã có
    cols = {c['name'] for c in sa.inspect(op.get_bind()).get_columns('users')}
    with op.batch_alter_table('users', schema=None) as batch_op:
        if 'failed_logins' not in cols:
            batch_op.add_column(sa.Column('failed_logins', sa.Integer(), nullable=False, server_default='0'))
        if 'locked_until' not in cols:
            batch_op.add_column(sa.Column('locked_until', sa.DateTime(), nullable=True))


def downgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('locked_until')
        batch_op.drop_column('failed_logins')
