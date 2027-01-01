import os
from pathlib import Path
from datetime import datetime, timedelta, timezone

import jwt

from dotenv import load_dotenv
from pwdlib import PasswordHash

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import (
    OAuth2PasswordBearer,
    OAuth2PasswordRequestForm
)

from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import get_db
from models import User


load_dotenv(Path(__file__).with_name(".env"))

SECRET_KEY = os.getenv("JWT_SECRET_KEY")

if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError("Valid JWT_SECRET_KEY is required")

ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 30

password_hasher = PasswordHash.recommended()

DUMMY_HASH = password_hasher.hash(
    "unused-dummy-password"
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="auth/login"
)


class RegisterRequest(BaseModel):

    email: EmailStr

    password: str = Field(
        min_length=12,
        max_length=128
    )


def hash_password(password):

    return password_hasher.hash(password)


def verify_password(password, hashed_password):

    return password_hasher.verify(
        password,
        hashed_password
    )


def authentication_error():

    return HTTPException(
        status_code=401,
        detail="Invalid credentials or expired token",
        headers={"WWW-Authenticate": "Bearer"}
    )


def create_access_token(user_id):

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(
            minutes=TOKEN_EXPIRE_MINUTES
        )
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
    
):

    try:

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={
                "require": ["sub", "iat", "exp"]
            }
        )

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, TypeError):

        raise authentication_error()

    user = db.get(User, user_id)

    if user is None or not user.is_active:

        raise authentication_error()

    return user


@router.post("/register", status_code=201)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db)
    
):
    if os.getenv("ALLOW_PUBLIC_REGISTRATION", "true").lower() != "true":
            raise HTTPException(
                status_code=403,
                detail="Public registration is currently disabled."
            )
    email = request.email.lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:

        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    user = User(
        email=email,
        hashed_password=hash_password(
            request.password
        ),
        role="member"
    )

    try:

        db.add(user)
        db.commit()
        db.refresh(user)

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    return {
        "id": user.id,
        "email": user.email,
        "role": user.role
    }


@router.post("/login")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):

    if len(form_data.password) > 128:

        raise authentication_error()

    user = db.query(User).filter(
        User.email == form_data.username.strip().lower()
    ).first()

    stored_hash = (
        user.hashed_password if user else DUMMY_HASH
    )

    valid_password = verify_password(
        form_data.password,
        stored_hash
    )

    if not user or not valid_password or not user.is_active:

        raise authentication_error()

    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer"
    }


@router.get("/me")
def get_profile(
    user: User = Depends(get_current_user)
):

    return {
        "id": user.id,
        "email": user.email,
        "role": user.role
    }
def require_admin(
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator access required"
        )

    return current_user