"""
Pharma AI - Authentication Routes
"""
from datetime import datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext

from ..config import get_settings
from ..schemas import LoginRequest, AuthTokens, UserResponse

router = APIRouter()
settings = get_settings()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    """Create JWT access token."""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash password."""
    return pwd_context.hash(password)


@router.post("/login", response_model=AuthTokens)
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    """
    Authenticate user and return tokens.
    """
    # TODO: Implement actual database lookup
    # For now, return mock tokens for development
    access_token = create_access_token(
        data={"sub": form_data.username, "type": "access"}
    )
    refresh_token = create_access_token(
        data={"sub": form_data.username, "type": "refresh"},
        expires_delta=timedelta(days=settings.refresh_token_expire_days)
    )
    
    return AuthTokens(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60
    )


@router.post("/refresh", response_model=AuthTokens)
async def refresh_token(refresh_token: str):
    """Refresh access token using refresh token."""
    try:
        payload = jwt.decode(
            refresh_token, 
            settings.jwt_secret_key, 
            algorithms=[settings.jwt_algorithm]
        )
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    access_token = create_access_token(data={"sub": username, "type": "access"})
    new_refresh = create_access_token(
        data={"sub": username, "type": "refresh"},
        expires_delta=timedelta(days=settings.refresh_token_expire_days)
    )
    
    return AuthTokens(
        access_token=access_token,
        refresh_token=new_refresh,
        expires_in=settings.access_token_expire_minutes * 60
    )


@router.get("/me")
async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    """Get current authenticated user."""
    try:
        payload = jwt.decode(
            token, 
            settings.jwt_secret_key, 
            algorithms=[settings.jwt_algorithm]
        )
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # TODO: Return actual user from database
    return {"email": username, "role": "admin"}


@router.post("/logout")
async def logout(token: Annotated[str, Depends(oauth2_scheme)]):
    """Logout user (invalidate token)."""
    # TODO: Add token to blacklist in Redis
    return {"message": "Successfully logged out"}
