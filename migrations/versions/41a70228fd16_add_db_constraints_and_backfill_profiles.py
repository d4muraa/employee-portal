"""add_db_constraints_and_backfill_profiles

Revision ID: 41a70228fd16
Revises: 7042165994e8
Create Date: 2026-12-08 01:52:47.656171

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '41a70228fd16'
down_revision = '7042165994e8'
branch_labels = None
depends_on = None


def upgrade():
    # Backfill EmployeeProfile untuk user lama yang belum punya profil (#2)
    op.execute(
        """
        INSERT INTO employee_profiles (user_id, display_name)
        SELECT u.id, u.username
        FROM users u
        LEFT JOIN employee_profiles p ON p.user_id = u.id
        WHERE p.id IS NULL
        """
    )

    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.create_check_constraint(
            "ck_users_role",
            "role IN ('employee', 'hr', 'admin')",
        )

    # Functional unique index untuk mencegah duplikat username beda kapitalisasi (N2)
    op.create_index(
        "ix_users_username_lower",
        "users",
        [sa.text("lower(username)")],
        unique=True,
    )

    with op.batch_alter_table("payslips", schema=None) as batch_op:
        batch_op.create_unique_constraint(
            "uq_payslips_user_period",
            ["user_id", "period"],
        )

    with op.batch_alter_table("leave_requests", schema=None) as batch_op:
        batch_op.create_check_constraint(
            "ck_leave_requests_status",
            "status IN ('pending', 'approved', 'rejected')",
        )


def downgrade():
    with op.batch_alter_table("leave_requests", schema=None) as batch_op:
        batch_op.drop_constraint("ck_leave_requests_status", type_="check")

    with op.batch_alter_table("payslips", schema=None) as batch_op:
        batch_op.drop_constraint("uq_payslips_user_period", type_="unique")

    op.drop_index("ix_users_username_lower", table_name="users")

    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_constraint("ck_users_role", type_="check")