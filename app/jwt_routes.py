
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from app.schemas import UserCreate
from app.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.users import get_session

router = APIRouter(tags=["JWT Authentication"])


class EmailLogin(BaseModel):
    email: EmailStr
    password: str


@router.post("/register", status_code=201)
def register(data: UserCreate, session: Session = Depends(get_session)):
    user = User(
        username=data.username,
        email=str(data.email),
        password_hash=hash_password(data.password),
    )
    session.add(user)

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Username or email already exists",
        )

    session.refresh(user)
    return {
        "message": "Registration successful",
        "user_id": user.id,
    }


@router.post("/login")
def login(data: EmailLogin, session: Session = Depends(get_session)):
    user = session.scalar(
        select(User).where(User.email == str(data.email))
    )

    if user is None or not verify_password(
        data.password, user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    token = create_access_token(user.id)

    return {
        "message": "Login successful",
        "access_token": token,
        "token_type": "bearer",
    }
    
import os
import jwt
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

bearer_scheme = HTTPBearer(auto_error=False)


@router.get("/me")
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    session: Session = Depends(get_session),
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Missing token")

    secret = os.getenv("JWT_SECRET_KEY")

    if not secret:
        raise HTTPException(status_code=500, detail="JWT not configured")

    try:
        payload = jwt.decode(
            credentials.credentials,
            secret,
            algorithms=["HS256"],
        )
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = session.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=401, detail="User not found")

    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
    }

