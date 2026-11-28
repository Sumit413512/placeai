"""Add governed external opportunity intelligence workflow."""

import sqlalchemy as sa
from alembic import op

revision = "20261129_0035"
down_revision = "20261123_0034"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "opportunity_sources",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(160), nullable=False, unique=True),
        sa.Column("source_type", sa.String(40), nullable=False),
        sa.Column("base_url", sa.String(500), nullable=False),
        sa.Column("ingestion_mode", sa.String(40), nullable=False, server_default="manual"),
        sa.Column("permission_status", sa.String(40), nullable=False, server_default="pending"),
        sa.Column("trust_tier", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("last_synced_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_opportunity_sources_source_type", "opportunity_sources", ["source_type"])
    op.create_index("ix_opportunity_sources_permission_status", "opportunity_sources", ["permission_status"])
    op.create_table(
        "verified_opportunities",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("source_id", sa.String(), sa.ForeignKey("opportunity_sources.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("external_id", sa.String(240), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False, unique=True),
        sa.Column("canonical_url", sa.String(1000), nullable=False),
        sa.Column("apply_url", sa.String(1000), nullable=False),
        sa.Column("company_name", sa.String(250), nullable=False),
        sa.Column("company_domain", sa.String(240)),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("location", sa.String(240)),
        sa.Column("work_mode", sa.String(40)),
        sa.Column("employment_type", sa.String(60)),
        sa.Column("salary_range", sa.String(160)),
        sa.Column("experience_required", sa.String(160)),
        sa.Column("required_skills_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("eligible_degrees_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("eligible_branches_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("eligible_years_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("applicant_count", sa.Integer()),
        sa.Column("posted_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime()),
        sa.Column("source_status", sa.String(30), nullable=False, server_default="open"),
        sa.Column("review_status", sa.String(30), nullable=False, server_default="needs_review"),
        sa.Column("risk_score", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("verification_score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("risk_flags_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("evidence_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("raw_payload_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("reviewed_by_user_id", sa.String(), sa.ForeignKey("users.id")),
        sa.Column("reviewed_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("source_id", "external_id", name="uq_verified_opportunity_source_external"),
    )
    for name, columns in (
        ("ix_verified_opportunities_source_id", ["source_id"]),
        ("ix_verified_opportunities_fingerprint", ["fingerprint"]),
        ("ix_verified_opportunities_company_name", ["company_name"]),
        ("ix_verified_opportunities_company_domain", ["company_domain"]),
        ("ix_verified_opportunities_title", ["title"]),
        ("ix_verified_opportunities_posted_at", ["posted_at"]),
        ("ix_verified_opportunities_expires_at", ["expires_at"]),
        ("ix_verified_opportunities_review_status", ["review_status"]),
        ("ix_verified_opportunities_review_fresh", ["review_status", "expires_at"]),
    ): op.create_index(name, "verified_opportunities", columns)
    op.create_table(
        "opportunity_publications",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("opportunity_id", sa.String(), sa.ForeignKey("verified_opportunities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("organization_id", sa.String(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("published_by_user_id", sa.String(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("targeting_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("published_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("opportunity_id", "organization_id", name="uq_opportunity_publication_org"),
    )
    op.create_index("ix_opportunity_publications_opportunity_id", "opportunity_publications", ["opportunity_id"])
    op.create_index("ix_opportunity_publications_organization_id", "opportunity_publications", ["organization_id"])
    op.create_table(
        "opportunity_reports",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("opportunity_id", sa.String(), sa.ForeignKey("verified_opportunities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reporter_user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reason", sa.String(80), nullable=False),
        sa.Column("details", sa.Text()),
        sa.Column("status", sa.String(30), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("opportunity_id", "reporter_user_id", name="uq_opportunity_reporter"),
    )
    op.create_index("ix_opportunity_reports_opportunity_id", "opportunity_reports", ["opportunity_id"])
    op.create_index("ix_opportunity_reports_reporter_user_id", "opportunity_reports", ["reporter_user_id"])


def downgrade():
    op.drop_table("opportunity_reports")
    op.drop_table("opportunity_publications")
    op.drop_table("verified_opportunities")
    op.drop_table("opportunity_sources")

