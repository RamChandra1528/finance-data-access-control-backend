from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import require_roles
from app.db import get_db
from app.models import FinancialRecord, RecordType, Role, User
from app.schemas import RecordCreate, RecordListResponse, RecordResponse, RecordUpdate
from app.services import get_record_or_404


router = APIRouter(prefix="/records", tags=["Financial Records"])


@router.post("", response_model=RecordResponse, status_code=status.HTTP_201_CREATED)
def create_record(
    payload: RecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(Role.ADMIN)),
):
    record = FinancialRecord(**payload.model_dump(), created_by=current_user.id)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("", response_model=RecordListResponse)
def list_records(
    start_date: date | None = None,
    end_date: date | None = None,
    category: str | None = Query(default=None, min_length=2, max_length=80),
    record_type: RecordType | None = Query(default=None, alias="type"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ANALYST, Role.ADMIN)),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="start_date cannot be later than end_date.",
        )

    filters = [FinancialRecord.is_deleted.is_(False)]
    if start_date:
        filters.append(FinancialRecord.entry_date >= start_date)
    if end_date:
        filters.append(FinancialRecord.entry_date <= end_date)
    if category:
        filters.append(func.lower(FinancialRecord.category) == category.strip().lower())
    if record_type:
        filters.append(FinancialRecord.type == record_type)

    base_query = select(FinancialRecord).where(*filters)
    total = db.scalar(select(func.count()).select_from(base_query.subquery()))
    records = db.scalars(
        base_query
        .order_by(FinancialRecord.entry_date.desc(), FinancialRecord.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return RecordListResponse(items=records, total=total or 0)


@router.get("/{record_id}", response_model=RecordResponse)
def get_record(
    record_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ANALYST, Role.ADMIN)),
):
    return get_record_or_404(db, record_id)


@router.patch("/{record_id}", response_model=RecordResponse)
def update_record(
    record_id: int,
    payload: RecordUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN)),
):
    record = get_record_or_404(db, record_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(record, field, value)
    db.commit()
    db.refresh(record)
    return record


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(
    record_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN)),
):
    record = get_record_or_404(db, record_id)
    record.is_deleted = True
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
