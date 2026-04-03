from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_roles
from app.db import get_db
from app.models import Role, User
from app.schemas import DashboardInsights, DashboardSummary
from app.services import build_insights, build_summary


router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_summary(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.VIEWER, Role.ANALYST, Role.ADMIN)),
):
    return build_summary(db)


@router.get("/insights", response_model=DashboardInsights)
def get_insights(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ANALYST, Role.ADMIN)),
):
    return build_insights(db)
