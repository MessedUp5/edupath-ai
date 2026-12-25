from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Index, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Prediction(Base):
    __tablename__ = "predictions"

    __table_args__ = (
        Index(
            "ix_predictions_student_id_created_at",
            "student_id",
            "created_at",
        ),
        Index(
            "ix_predictions_model_id",
            "model_id",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid4,
    )

    student_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("students.id", ondelete="RESTRICT"),
        nullable=False,
    )

    model_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("ml_models.id", ondelete="RESTRICT"),
        nullable=False,
    )

    input_features: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )

    result: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )

    explanation: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
