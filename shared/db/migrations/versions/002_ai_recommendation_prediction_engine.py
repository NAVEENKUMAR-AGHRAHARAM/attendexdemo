"""AI recommendation and prediction engine tables

Revision ID: 002_ai_engine
Revises: 001_initial
Create Date: 2026-07-03 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "002_ai_engine"
down_revision = "001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_prediction",
        sa.Column("prediction_id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True), sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("organization_id", UUID(as_uuid=True), sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("model_name", sa.String(200)),
        sa.Column("model_version", sa.String(100)),
        sa.Column("prediction_type", sa.String(100), nullable=False),
        sa.Column("prediction_date", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("risk_score", sa.Numeric(5, 4)),
        sa.Column("risk_category", sa.String(50)),
        sa.Column("confidence_score", sa.Numeric(5, 4)),
        sa.Column("top_risk_factors", JSONB),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("prediction_type IN ('ATTRITION')", name="ck_prediction_type"),
    )
    op.create_index("ix_ai_prediction_employee_type_date", "ai_prediction", ["employee_id", "prediction_type", "prediction_date"])
    op.create_index("ix_ai_prediction_organization_type", "ai_prediction", ["organization_id", "prediction_type"])

    op.create_table(
        "ai_recommendation",
        sa.Column("recommendation_id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True), sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("organization_id", UUID(as_uuid=True), sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("recommendation_type", sa.String(100), nullable=False),
        sa.Column("model_name", sa.String(200)),
        sa.Column("model_version", sa.String(100)),
        sa.Column("recommendation_date", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("readiness_score", sa.Numeric(5, 4)),
        sa.Column("readiness_category", sa.String(50)),
        sa.Column("recommendation_text", sa.Text),
        sa.Column("gap_areas", JSONB),
        sa.Column("ranking_data", JSONB),
        sa.Column("confidence_score", sa.Numeric(5, 4)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "recommendation_type IN ('PROMOTION_READINESS','SKILL_GAP_ANALYSIS','EMPLOYEE_RANKING')",
            name="ck_recommendation_type",
        ),
    )
    op.create_index("ix_ai_recommendation_employee_type_date", "ai_recommendation", ["employee_id", "recommendation_type", "recommendation_date"])
    op.create_index("ix_ai_recommendation_organization_type", "ai_recommendation", ["organization_id", "recommendation_type"])

    op.create_table(
        "ai_model_registry",
        sa.Column("registry_id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("model_name", sa.String(200)),
        sa.Column("model_type", sa.String(100)),
        sa.Column("mlflow_run_id", sa.String(200)),
        sa.Column("mlflow_version", sa.String(100)),
        sa.Column("stage", sa.String(50)),
        sa.Column("metrics", JSONB),
        sa.Column("hyperparameters", JSONB),
        sa.Column("registered_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("stage IN ('STAGING','PRODUCTION','ARCHIVED')", name="ck_model_stage"),
    )
    op.create_index("ix_ai_model_registry_name_stage", "ai_model_registry", ["model_name", "stage"])

    op.create_table(
        "ai_embedding",
        sa.Column("embedding_id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True), sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("embedding_type", sa.String(100), nullable=False),
        sa.Column("milvus_collection", sa.String(100)),
        sa.Column("milvus_id", sa.String(200)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("embedding_type IN ('FACE','DOCUMENT','PERFORMANCE_REVIEW')", name="ck_embedding_type"),
    )


def downgrade() -> None:
    op.drop_table("ai_embedding")
    op.drop_index("ix_ai_model_registry_name_stage", table_name="ai_model_registry")
    op.drop_table("ai_model_registry")
    op.drop_index("ix_ai_recommendation_organization_type", table_name="ai_recommendation")
    op.drop_index("ix_ai_recommendation_employee_type_date", table_name="ai_recommendation")
    op.drop_table("ai_recommendation")
    op.drop_index("ix_ai_prediction_organization_type", table_name="ai_prediction")
    op.drop_index("ix_ai_prediction_employee_type_date", table_name="ai_prediction")
    op.drop_table("ai_prediction")
