from fastapi import HTTPException
from pydantic import BaseModel, StrictBool
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models import User
from auth import require_admin


router = APIRouter(
    prefix="/admin",
    tags=["Administration"]
)
class UserStatusUpdate(BaseModel):
    is_active: StrictBool

@router.get("/users")
def get_all_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    users = db.query(User).order_by(User.id).all()

    return {
        "total_users": len(users),
        "users": [
            {
                "id": user.id,
                "email": user.email,
                "role": user.role,
                "is_active": user.is_active,
                "created_at": user.created_at
            }
            for user in users
        ]
    }
    
@router.patch("/users/{user_id}/status")
def update_user_status(
    user_id: int,
    request: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if user.id == current_user.id:
        raise HTTPException(
            status_code=400,
            detail="Cannot deactivate your own account"
        )

    if user.role != "member":
        raise HTTPException(
            status_code=403,
            detail="Only member accounts can be managed"
        )

    user.is_active = request.is_active

    db.commit()
    db.refresh(user)

    return {
        "message": "User status updated successfully",
        "user_id": user.id,
        "email": user.email,
        "is_active": user.is_active
    }