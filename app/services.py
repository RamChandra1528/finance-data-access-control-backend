from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import FinancialRecord, RecordType, Role, User
from app.schemas import DashboardInsights, DashboardSummary, TrendPoint


def get_allowed_actions(role: Role) -> list[str]:
    from app.auth import ROLE_ACTIONS

    return ROLE_ACTIONS[role]


def ensure_unique_email(db: Session, email: str, excluded_user_id: int | None = None) -> None:
    query = select(User).where(User.email == email)
    if excluded_user_id is not None:
        query = query.where(User.id != excluded_user_id)
    existing_user = db.scalar(query)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        )


def get_record_or_404(db: Session, record_id: int) -> FinancialRecord:
    record = db.scalar(
        select(FinancialRecord).where(
            FinancialRecord.id == record_id,
            FinancialRecord.is_deleted.is_(False),
        )
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Financial record not found.",
        )
    return record


def build_summary(db: Session) -> DashboardSummary:
    totals = db.execute(
        select(
            func.coalesce(
                func.sum(
                    case((FinancialRecord.type == RecordType.INCOME, FinancialRecord.amount), else_=0)
                ),
                0,
            ).label("income"),
            func.coalesce(
                func.sum(
                    case((FinancialRecord.type == RecordType.EXPENSE, FinancialRecord.amount), else_=0)
                ),
                0,
            ).label("expenses"),
            func.count(FinancialRecord.id).label("record_count"),
        ).where(FinancialRecord.is_deleted.is_(False))
    ).one()

    recent_activity = db.scalars(
        select(FinancialRecord)
        .where(FinancialRecord.is_deleted.is_(False))
        .order_by(FinancialRecord.entry_date.desc(), FinancialRecord.created_at.desc())
        .limit(5)
    ).all()

    total_income = Decimal(str(totals.income))
    total_expenses = Decimal(str(totals.expenses))

    return DashboardSummary(
        total_income=total_income,
        total_expenses=total_expenses,
        net_balance=total_income - total_expenses,
        record_count=totals.record_count,
        recent_activity=recent_activity,
    )


def build_insights(db: Session) -> DashboardInsights:
    category_rows = db.execute(
        select(
            FinancialRecord.category,
            func.coalesce(func.sum(FinancialRecord.amount), 0).label("total"),
        )
        .where(FinancialRecord.is_deleted.is_(False))
        .group_by(FinancialRecord.category)
        .order_by(func.sum(FinancialRecord.amount).desc(), FinancialRecord.category.asc())
    ).all()

    month_bucket = func.strftime("%Y-%m", FinancialRecord.entry_date)
    trend_rows = db.execute(
        select(
            month_bucket.label("period"),
            func.coalesce(
                func.sum(
                    case((FinancialRecord.type == RecordType.INCOME, FinancialRecord.amount), else_=0)
                ),
                0,
            ).label("income"),
            func.coalesce(
                func.sum(
                    case((FinancialRecord.type == RecordType.EXPENSE, FinancialRecord.amount), else_=0)
                ),
                0,
            ).label("expenses"),
        )
        .where(FinancialRecord.is_deleted.is_(False))
        .group_by(month_bucket)
        .order_by(month_bucket.asc())
    ).all()

    monthly_trends = []
    for row in trend_rows:
        income = Decimal(str(row.income))
        expenses = Decimal(str(row.expenses))
        monthly_trends.append(
            TrendPoint(
                period=row.period,
                income=income,
                expenses=expenses,
                net=income - expenses,
            )
        )

    return DashboardInsights(
        category_breakdown=[
            {"category": row.category, "total": Decimal(str(row.total))} for row in category_rows
        ],
        monthly_trends=monthly_trends,
    )


def seed_defaults(db: Session) -> None:
    existing_user = db.scalar(select(User.id).limit(1))
    if existing_user:
        return

    users = [
        User(full_name="Ava Admin", email="admin@finance.local", role=Role.ADMIN, is_active=True),
        User(
            full_name="Noah Analyst",
            email="analyst@finance.local",
            role=Role.ANALYST,
            is_active=True,
        ),
        User(full_name="Vera Viewer", email="viewer@finance.local", role=Role.VIEWER, is_active=True),
        User(full_name="Ian Inactive", email="inactive@finance.local", role=Role.VIEWER, is_active=False),
    ]
    db.add_all(users)
    db.flush()

    sample_records = [
        FinancialRecord(
            amount=Decimal("5500.00"),
            type=RecordType.INCOME,
            category="Salary",
            entry_date=date(2026, 3, 1),
            notes="Monthly salary credit",
            created_by=users[0].id,
        ),
        FinancialRecord(
            amount=Decimal("900.00"),
            type=RecordType.EXPENSE,
            category="Rent",
            entry_date=date(2026, 3, 3),
            notes="Apartment rent",
            created_by=users[0].id,
        ),
        FinancialRecord(
            amount=Decimal("240.50"),
            type=RecordType.EXPENSE,
            category="Groceries",
            entry_date=date(2026, 3, 6),
            notes="Weekly groceries",
            created_by=users[1].id,
        ),
        FinancialRecord(
            amount=Decimal("430.00"),
            type=RecordType.INCOME,
            category="Freelance",
            entry_date=date(2026, 4, 1),
            notes="Side project payout",
            created_by=users[1].id,
        ),
    ]
    db.add_all(sample_records)
