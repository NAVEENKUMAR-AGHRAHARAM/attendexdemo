"""
Recognition, AI/Analytics, Notifications, Security, Audit, Reporting, File models
"""
import uuid
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List

from sqlalchemy import (
    String, Integer, Boolean, Text, Date, Numeric,
    ForeignKey, CheckConstraint, BigInteger, ARRAY
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.db.base import Base, TimestampMixin


# ─── Recognition & Rewards ────────────────────────────────────────────────────

class RecognitionCategory(Base, TimestampMixin):
    __tablename__ = "recognition_category"

    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    category_name: Mapped[str] = mapped_column(String(200), nullable=False)
    points_value: Mapped[Optional[int]] = mapped_column(Integer)
    icon_url: Mapped[Optional[str]] = mapped_column(Text)


class Recognition(Base, TimestampMixin):
    __tablename__ = "recognition"

    recognition_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    giver_employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    receiver_employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    category_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("recognition_category.category_id")
    )
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")

    reactions: Mapped[List["RecognitionReaction"]] = relationship(back_populates="recognition")
    comments: Mapped[List["RecognitionComment"]] = relationship(back_populates="recognition")


class Reward(Base, TimestampMixin):
    __tablename__ = "reward"

    reward_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    reward_name: Mapped[Optional[str]] = mapped_column(String(200))
    reward_type: Mapped[Optional[str]] = mapped_column(String(100))
    value: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2))
    description: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")


class EmployeeReward(Base, TimestampMixin):
    __tablename__ = "employee_reward"

    employee_reward_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    reward_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reward.reward_id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    awarded_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    awarded_date: Mapped[Optional[date]] = mapped_column(Date)
    reason: Mapped[Optional[str]] = mapped_column(Text)


class Badge(Base, TimestampMixin):
    __tablename__ = "badge"

    badge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    badge_name: Mapped[Optional[str]] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(Text)
    icon_url: Mapped[Optional[str]] = mapped_column(Text)
    criteria: Mapped[Optional[str]] = mapped_column(Text)
    points_required: Mapped[Optional[int]] = mapped_column(Integer)


class EmployeeBadge(Base):
    __tablename__ = "employee_badge"

    employee_badge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    badge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("badge.badge_id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    awarded_at: Mapped[Optional[datetime]] = mapped_column()
    created_at: Mapped[datetime] = mapped_column()


class Leaderboard(Base):
    __tablename__ = "leaderboard"

    leaderboard_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    period: Mapped[Optional[str]] = mapped_column(String(50))
    total_points: Mapped[int] = mapped_column(Integer, default=0)
    rank: Mapped[Optional[int]] = mapped_column(Integer)
    updated_at: Mapped[Optional[datetime]] = mapped_column()


class RecognitionReaction(Base):
    __tablename__ = "recognition_reaction"

    reaction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    recognition_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("recognition.recognition_id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    reaction_type: Mapped[Optional[str]] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column()

    recognition: Mapped["Recognition"] = relationship(back_populates="reactions")


class RecognitionComment(Base, TimestampMixin):
    __tablename__ = "recognition_comment"

    comment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    recognition_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("recognition.recognition_id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    comment_text: Mapped[Optional[str]] = mapped_column(Text)

    recognition: Mapped["Recognition"] = relationship(back_populates="comments")


# ─── AI & Analytics ───────────────────────────────────────────────────────────

class AIRecommendation(Base):
    __tablename__ = "ai_recommendation"
    __table_args__ = (
        CheckConstraint(
            "recommendation_type IN ('PROMOTION_READINESS','SKILL_GAP_ANALYSIS','EMPLOYEE_RANKING')",
            name="ck_recommendation_type"
        ),
    )

    recommendation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    recommendation_type: Mapped[str] = mapped_column(String(100))
    model_name: Mapped[Optional[str]] = mapped_column(String(200))
    model_version: Mapped[Optional[str]] = mapped_column(String(100))
    recommendation_date: Mapped[Optional[datetime]] = mapped_column()
    readiness_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4))
    readiness_category: Mapped[Optional[str]] = mapped_column(String(50))
    recommendation_text: Mapped[Optional[str]] = mapped_column(Text)
    gap_areas: Mapped[Optional[dict]] = mapped_column(JSONB)
    ranking_data: Mapped[Optional[dict]] = mapped_column(JSONB)
    confidence_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4))
    created_at: Mapped[datetime] = mapped_column()


class AIPrediction(Base):
    __tablename__ = "ai_prediction"
    __table_args__ = (
        CheckConstraint(
            "prediction_type IN ('ATTRITION')",
            name="ck_prediction_type"
        ),
    )

    prediction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    model_name: Mapped[Optional[str]] = mapped_column(String(200))
    model_version: Mapped[Optional[str]] = mapped_column(String(100))
    prediction_type: Mapped[str] = mapped_column(String(100))
    prediction_date: Mapped[Optional[datetime]] = mapped_column()
    risk_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4))
    risk_category: Mapped[Optional[str]] = mapped_column(String(50))
    confidence_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4))
    top_risk_factors: Mapped[Optional[dict]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column()


class AIPrompt(Base):
    __tablename__ = "ai_prompt"
    __table_args__ = (
        CheckConstraint(
            "role IN ('employee','manager','hr')",
            name="ck_ai_prompt_role"
        ),
    )

    prompt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    session_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    query_text: Mapped[Optional[str]] = mapped_column(Text)
    query_audio_url: Mapped[Optional[str]] = mapped_column(Text)
    transcribed_text: Mapped[Optional[str]] = mapped_column(Text)
    role: Mapped[Optional[str]] = mapped_column(String(50))
    intent_classified: Mapped[Optional[str]] = mapped_column(String(100))
    entities_extracted: Mapped[Optional[dict]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column()

    response: Mapped[Optional["AIResponse"]] = relationship(back_populates="prompt", uselist=False)


class AIResponse(Base):
    __tablename__ = "ai_response"

    response_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    prompt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ai_prompt.prompt_id"), nullable=False
    )
    response_text: Mapped[Optional[str]] = mapped_column(Text)
    structured_data: Mapped[Optional[dict]] = mapped_column(JSONB)
    confidence_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4))
    processing_time_ms: Mapped[Optional[int]] = mapped_column(Integer)
    model_used: Mapped[Optional[str]] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column()

    prompt: Mapped["AIPrompt"] = relationship(back_populates="response")


class AIFeedback(Base):
    __tablename__ = "ai_feedback"
    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_ai_feedback_rating"),
    )

    feedback_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    response_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ai_response.response_id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    rating: Mapped[Optional[int]] = mapped_column(Integer)
    feedback_text: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column()


class AIModelRegistry(Base):
    __tablename__ = "ai_model_registry"
    __table_args__ = (
        CheckConstraint(
            "stage IN ('STAGING','PRODUCTION','ARCHIVED')",
            name="ck_model_stage"
        ),
    )

    registry_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    model_name: Mapped[Optional[str]] = mapped_column(String(200))
    model_type: Mapped[Optional[str]] = mapped_column(String(100))
    mlflow_run_id: Mapped[Optional[str]] = mapped_column(String(200))
    mlflow_version: Mapped[Optional[str]] = mapped_column(String(100))
    stage: Mapped[Optional[str]] = mapped_column(String(50))
    metrics: Mapped[Optional[dict]] = mapped_column(JSONB)
    hyperparameters: Mapped[Optional[dict]] = mapped_column(JSONB)
    registered_at: Mapped[Optional[datetime]] = mapped_column()
    created_at: Mapped[datetime] = mapped_column()


class AIEmbedding(Base):
    __tablename__ = "ai_embedding"
    __table_args__ = (
        CheckConstraint(
            "embedding_type IN ('FACE','DOCUMENT','PERFORMANCE_REVIEW')",
            name="ck_embedding_type"
        ),
    )

    embedding_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    embedding_type: Mapped[str] = mapped_column(String(100))
    milvus_collection: Mapped[Optional[str]] = mapped_column(String(100))
    milvus_id: Mapped[Optional[str]] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column()


class VectorReference(Base):
    __tablename__ = "vector_reference"

    reference_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    document_type: Mapped[Optional[str]] = mapped_column(String(100))
    content_preview: Mapped[Optional[str]] = mapped_column(Text)
    milvus_id: Mapped[Optional[str]] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column()


# ─── Notifications ────────────────────────────────────────────────────────────

class Notification(Base):
    __tablename__ = "notification"
    __table_args__ = (
        CheckConstraint(
            "channel IN ('PUSH','EMAIL','SMS')",
            name="ck_notification_channel"
        ),
    )

    notification_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    notification_type: Mapped[Optional[str]] = mapped_column(String(100))
    title: Mapped[Optional[str]] = mapped_column(String(300))
    message: Mapped[Optional[str]] = mapped_column(Text)
    channel: Mapped[Optional[str]] = mapped_column(String(50))
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    read_at: Mapped[Optional[datetime]] = mapped_column()
    delivered_at: Mapped[Optional[datetime]] = mapped_column()
    created_at: Mapped[datetime] = mapped_column()


class NotificationTemplate(Base, TimestampMixin):
    __tablename__ = "notification_template"

    template_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id")
    )
    template_name: Mapped[Optional[str]] = mapped_column(String(200))
    event_type: Mapped[Optional[str]] = mapped_column(String(200))
    channel: Mapped[Optional[str]] = mapped_column(String(50))
    subject: Mapped[Optional[str]] = mapped_column(String(500))
    body: Mapped[str] = mapped_column(Text, nullable=False)


class NotificationLog(Base):
    __tablename__ = "notification_log"
    __table_args__ = (
        CheckConstraint(
            "status IN ('SENT','FAILED','PENDING')",
            name="ck_notification_log_status"
        ),
    )

    log_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    notification_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("notification.notification_id")
    )
    channel: Mapped[Optional[str]] = mapped_column(String(50))
    status: Mapped[Optional[str]] = mapped_column(String(50))
    provider_response: Mapped[Optional[str]] = mapped_column(Text)
    sent_at: Mapped[Optional[datetime]] = mapped_column()
    created_at: Mapped[datetime] = mapped_column()


class EmailQueue(Base):
    __tablename__ = "email_queue"

    queue_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    to_email: Mapped[str] = mapped_column(String(200), nullable=False)
    subject: Mapped[Optional[str]] = mapped_column(String(500))
    body: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(50), default="PENDING")
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    scheduled_at: Mapped[Optional[datetime]] = mapped_column()
    sent_at: Mapped[Optional[datetime]] = mapped_column()
    created_at: Mapped[datetime] = mapped_column()


class PushNotification(Base):
    __tablename__ = "push_notification"

    push_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    device_token: Mapped[Optional[str]] = mapped_column(Text)
    title: Mapped[Optional[str]] = mapped_column(String(300))
    body: Mapped[Optional[str]] = mapped_column(Text)
    data: Mapped[Optional[dict]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(50), default="PENDING")
    sent_at: Mapped[Optional[datetime]] = mapped_column()
    created_at: Mapped[datetime] = mapped_column()


# ─── Security & IAM ───────────────────────────────────────────────────────────

class Users(Base, TimestampMixin):
    __tablename__ = "users"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id")
    )
    keycloak_user_id: Mapped[Optional[str]] = mapped_column(String(200), unique=True)
    email: Mapped[Optional[str]] = mapped_column(String(200), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_login: Mapped[Optional[datetime]] = mapped_column()
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False)


class Roles(Base, TimestampMixin):
    __tablename__ = "roles"
    __table_args__ = (
        CheckConstraint(
            "role_name IN ('EMPLOYEE','MANAGER','HR','ADMIN','SUPERADMIN')",
            name="ck_role_name"
        ),
    )

    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id")
    )
    role_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)


class Permissions(Base):
    __tablename__ = "permissions"
    __table_args__ = (
        CheckConstraint(
            "action IN ('READ','WRITE','UPDATE','DELETE')",
            name="ck_permission_action"
        ),
    )

    permission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    permission_name: Mapped[Optional[str]] = mapped_column(String(200))
    resource: Mapped[Optional[str]] = mapped_column(String(100))
    action: Mapped[Optional[str]] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column()


class RolePermission(Base):
    __tablename__ = "role_permission"

    role_permission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("roles.role_id"), nullable=False
    )
    permission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("permissions.permission_id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column()


class UserRole(Base):
    __tablename__ = "user_role"

    user_role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("roles.role_id"), nullable=False
    )
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    assigned_at: Mapped[Optional[datetime]] = mapped_column()
    created_at: Mapped[datetime] = mapped_column()


class OAuthClients(Base, TimestampMixin):
    __tablename__ = "oauth_clients"

    client_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    client_name: Mapped[Optional[str]] = mapped_column(String(200))
    client_secret_hash: Mapped[Optional[str]] = mapped_column(Text)
    redirect_uris: Mapped[Optional[list]] = mapped_column(JSONB)
    allowed_scopes: Mapped[Optional[list]] = mapped_column(JSONB)
    is_active: Mapped[Optional[bool]] = mapped_column(Boolean)


class RefreshTokens(Base):
    __tablename__ = "refresh_tokens"

    token_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    token_hash: Mapped[Optional[str]] = mapped_column(Text)
    expires_at: Mapped[Optional[datetime]] = mapped_column()
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column()


class LoginHistory(Base):
    __tablename__ = "login_history"

    history_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id")
    )
    ip_address: Mapped[Optional[str]] = mapped_column(String(45))
    user_agent: Mapped[Optional[str]] = mapped_column(Text)
    login_at: Mapped[Optional[datetime]] = mapped_column()
    logout_at: Mapped[Optional[datetime]] = mapped_column()
    success: Mapped[Optional[bool]] = mapped_column(Boolean)
    failure_reason: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column()


# ─── Audit & Logging ──────────────────────────────────────────────────────────

class AuditLog(Base):
    __tablename__ = "audit_log"

    audit_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    action: Mapped[Optional[str]] = mapped_column(String(200))
    entity_type: Mapped[Optional[str]] = mapped_column(String(100))
    entity_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    old_value: Mapped[Optional[dict]] = mapped_column(JSONB)
    new_value: Mapped[Optional[dict]] = mapped_column(JSONB)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45))
    created_at: Mapped[datetime] = mapped_column()


class ActivityLog(Base):
    __tablename__ = "activity_log"

    activity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id")
    )
    activity_type: Mapped[Optional[str]] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(Text)
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSONB)
    created_at: Mapped[datetime] = mapped_column()


class APILog(Base):
    __tablename__ = "api_log"

    api_log_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    method: Mapped[Optional[str]] = mapped_column(String(10))
    path: Mapped[Optional[str]] = mapped_column(Text)
    status_code: Mapped[Optional[int]] = mapped_column(Integer)
    response_time_ms: Mapped[Optional[int]] = mapped_column(Integer)
    request_body_size: Mapped[Optional[int]] = mapped_column(Integer)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45))
    created_at: Mapped[datetime] = mapped_column()


class ExceptionLog(Base):
    __tablename__ = "exception_log"

    exception_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    service_name: Mapped[Optional[str]] = mapped_column(String(100))
    error_type: Mapped[Optional[str]] = mapped_column(String(200))
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    stack_trace: Mapped[Optional[str]] = mapped_column(Text)
    request_id: Mapped[Optional[str]] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column()


class SchedulerLog(Base):
    __tablename__ = "scheduler_log"

    scheduler_log_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    job_name: Mapped[Optional[str]] = mapped_column(String(200))
    status: Mapped[Optional[str]] = mapped_column(String(50))
    start_time: Mapped[Optional[datetime]] = mapped_column()
    end_time: Mapped[Optional[datetime]] = mapped_column()
    records_processed: Mapped[Optional[int]] = mapped_column(Integer)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column()


class DataChangeLog(Base):
    __tablename__ = "data_change_log"
    __table_args__ = (
        CheckConstraint(
            "change_type IN ('INSERT','UPDATE','DELETE')",
            name="ck_change_type"
        ),
    )

    change_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    table_name: Mapped[Optional[str]] = mapped_column(String(100))
    record_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    changed_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    change_type: Mapped[Optional[str]] = mapped_column(String(20))
    changed_fields: Mapped[Optional[dict]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column()


# ─── Reporting ────────────────────────────────────────────────────────────────

class ReportDefinition(Base, TimestampMixin):
    __tablename__ = "report_definition"

    report_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id")
    )
    report_name: Mapped[Optional[str]] = mapped_column(String(200))
    report_type: Mapped[Optional[str]] = mapped_column(String(100))
    query_template: Mapped[Optional[str]] = mapped_column(Text)
    parameters_schema: Mapped[Optional[dict]] = mapped_column(JSONB)
    output_format: Mapped[Optional[str]] = mapped_column(String(50))


class ReportExecution(Base):
    __tablename__ = "report_execution"

    execution_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    report_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("report_definition.report_id")
    )
    executed_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    parameters: Mapped[Optional[dict]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(50), default="PENDING")
    file_url: Mapped[Optional[str]] = mapped_column(Text)
    executed_at: Mapped[Optional[datetime]] = mapped_column()
    completed_at: Mapped[Optional[datetime]] = mapped_column()
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column()


class Dashboard(Base, TimestampMixin):
    __tablename__ = "dashboard"

    dashboard_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id")
    )
    dashboard_name: Mapped[Optional[str]] = mapped_column(String(200))
    role: Mapped[Optional[str]] = mapped_column(String(100))
    widget_layout: Mapped[Optional[dict]] = mapped_column(JSONB)

    widgets: Mapped[List["DashboardWidget"]] = relationship(back_populates="dashboard")


class DashboardWidget(Base, TimestampMixin):
    __tablename__ = "dashboard_widget"

    widget_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dashboard_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("dashboard.dashboard_id"), nullable=False
    )
    widget_name: Mapped[Optional[str]] = mapped_column(String(200))
    widget_type: Mapped[Optional[str]] = mapped_column(String(100))
    data_source: Mapped[Optional[str]] = mapped_column(String(200))
    configuration: Mapped[Optional[dict]] = mapped_column(JSONB)
    position: Mapped[Optional[dict]] = mapped_column(JSONB)

    dashboard: Mapped["Dashboard"] = relationship(back_populates="widgets")


class AnalyticsSnapshot(Base):
    __tablename__ = "analytics_snapshot"

    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id")
    )
    snapshot_type: Mapped[Optional[str]] = mapped_column(String(100))
    snapshot_date: Mapped[Optional[date]] = mapped_column(Date)
    data: Mapped[Optional[dict]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column()


# ─── File Management ──────────────────────────────────────────────────────────

class FileStorage(Base, TimestampMixin):
    __tablename__ = "file_storage"

    file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id")
    )
    employee_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id")
    )
    file_name: Mapped[Optional[str]] = mapped_column(String(300))
    file_type: Mapped[Optional[str]] = mapped_column(String(100))
    file_size: Mapped[Optional[int]] = mapped_column(BigInteger)
    mime_type: Mapped[Optional[str]] = mapped_column(String(100))
    storage_path: Mapped[Optional[str]] = mapped_column(Text)
    bucket_name: Mapped[Optional[str]] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")

    metadata_records: Mapped[List["FileMetadata"]] = relationship(back_populates="file")


class FileMetadata(Base):
    __tablename__ = "file_metadata"

    metadata_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("file_storage.file_id"), nullable=False
    )
    metadata_key: Mapped[Optional[str]] = mapped_column(String(100))
    metadata_value: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column()

    file: Mapped["FileStorage"] = relationship(back_populates="metadata_records")


class FileAccessLog(Base):
    __tablename__ = "file_access_log"
    __table_args__ = (
        CheckConstraint(
            "access_type IN ('VIEW','DOWNLOAD')",
            name="ck_file_access_type"
        ),
    )

    access_log_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    file_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("file_storage.file_id")
    )
    accessed_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    access_type: Mapped[Optional[str]] = mapped_column(String(50))
    accessed_at: Mapped[Optional[datetime]] = mapped_column()
    created_at: Mapped[datetime] = mapped_column()


class FileShare(Base):
    __tablename__ = "file_share"

    share_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    file_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("file_storage.file_id")
    )
    shared_with: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    shared_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    expires_at: Mapped[Optional[datetime]] = mapped_column()
    access_level: Mapped[Optional[str]] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column()
