"""Add internal agreement references and opt-in partnership listings."""

from alembic import op
import sqlalchemy as sa

revision = "20270101_0041"
down_revision = "20261230_0040"
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    recruiter_columns = {column["name"] for column in inspector.get_columns("recruiter_profiles")}
    job_columns = {column["name"] for column in inspector.get_columns("jobs")}
    if "agreement_reference" not in recruiter_columns:
        op.add_column("recruiter_profiles", sa.Column("agreement_reference", sa.String(120), nullable=True))
    if "agreement_signed_on" not in recruiter_columns:
        op.add_column("recruiter_profiles", sa.Column("agreement_signed_on", sa.Date(), nullable=True))
    if "partnership_hiring" not in job_columns:
        op.add_column("jobs", sa.Column("partnership_hiring", sa.Boolean(), server_default=sa.false(), nullable=False))


def downgrade():
    # Earlier code can read the same tables. Keep recorded agreements on rollback.
    pass
