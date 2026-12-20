from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session
from src.config.db import get_db
from src.controllers import auth_controller as ctrl
from src.validators.user_validator import (
    RegisterRequest, UserResponse, ResendVerificationRequest,
)

router = APIRouter()

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, background_tasks: BackgroundTasks,
             db: Session = Depends(get_db)):
    return ctrl.register(data, db, background_tasks)

@router.get("/verify-email")
def verify_email(token: str = Query(min_length=20), db: Session = Depends(get_db)):
    return ctrl.verify_email(token, db)

@router.post("/resend-verification")
def resend_verification(data: ResendVerificationRequest, background_tasks: BackgroundTasks,
                        db: Session = Depends(get_db)):
    return ctrl.resend_verification(data.email, db, background_tasks)