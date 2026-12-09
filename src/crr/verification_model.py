"""Append-only records for the controlled Phase 6 verification slice."""

from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, ForeignKeyConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from crr.models import AwareDateTime, Base


class VerificationRecord(Base):
    __tablename__ = "synthetic_verification_records"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('exhibit', 'admission', 'claim', 'determination', 'reconciliation')",
            name="ck_synthetic_verification_kind",
        ),
        CheckConstraint(
            "(kind = 'admission' AND revision > 0 AND previous_revision IS NULL) OR "
            "(kind <> 'admission' AND ((revision = 1 AND previous_revision IS NULL) OR "
            "(revision > 1 AND previous_revision IS NOT NULL AND "
            "previous_revision = revision - 1)))",
            name="ck_synthetic_verification_predecessor",
        ),
        ForeignKeyConstraint(
            ["organization_id", "kind", "record_id", "previous_revision"],
            [
                "synthetic_verification_records.organization_id",
                "synthetic_verification_records.kind",
                "synthetic_verification_records.record_id",
                "synthetic_verification_records.revision",
            ],
        ),
        ForeignKeyConstraint(
            ["organization_id", "report_id"],
            ["execution_operations.organization_id", "execution_operations.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "created_by"], ["actors.organization_id", "actors.id"]
        ),
    )

    organization_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    kind: Mapped[str] = mapped_column(String(20), primary_key=True)
    record_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, primary_key=True)
    previous_revision: Mapped[int | None] = mapped_column(Integer)
    report_id: Mapped[str] = mapped_column(String(80))
    event_subject_id: Mapped[str] = mapped_column(String(80), unique=True)
    request_body: Mapped[dict] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(JSON)
    created_by: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(AwareDateTime())
