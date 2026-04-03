from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, condecimal, field_validator

from app.models import RecordType, Role


AmountDecimal = condecimal(gt=0, max_digits=12, decimal_places=2)


class UserBase(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    role: Role
    is_active: bool = True


class UserCreate(UserBase):
    pass


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None
    role: Role | None = None
    is_active: bool | None = None


class UserResponse(UserBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RecordBase(BaseModel):
    amount: AmountDecimal
    type: RecordType
    category: str = Field(min_length=2, max_length=80)
    entry_date: date
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Category cannot be blank.")
        return cleaned

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class RecordCreate(RecordBase):
    pass


class RecordUpdate(BaseModel):
    amount: AmountDecimal | None = None
    type: RecordType | None = None
    category: str | None = Field(default=None, min_length=2, max_length=80)
    entry_date: date | None = None
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Category cannot be blank.")
        return cleaned

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class RecordResponse(RecordBase):
    id: int
    created_by: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RecordListResponse(BaseModel):
    items: list[RecordResponse]
    total: int


class DashboardSummary(BaseModel):
    total_income: Decimal
    total_expenses: Decimal
    net_balance: Decimal
    record_count: int
    recent_activity: list[RecordResponse]


class CategoryTotal(BaseModel):
    category: str
    total: Decimal


class TrendPoint(BaseModel):
    period: str
    income: Decimal
    expenses: Decimal
    net: Decimal


class DashboardInsights(BaseModel):
    category_breakdown: list[CategoryTotal]
    monthly_trends: list[TrendPoint]


class MeResponse(BaseModel):
    user: UserResponse
    allowed_actions: list[str]
