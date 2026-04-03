from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.models import User
from app.schemas import MeResponse, UserResponse
from app.services import get_allowed_actions


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/me", response_model=MeResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return MeResponse(
        user=UserResponse.model_validate(current_user),
        allowed_actions=get_allowed_actions(current_user.role),
    )
