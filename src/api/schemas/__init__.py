"""
Pharma AI - Pydantic Schemas
"""
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field


# Auth Schemas
class LoginRequest(BaseModel):
    """Login request schema."""
    email: EmailStr
    password: str


class AuthTokens(BaseModel):
    """Auth tokens response schema."""
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int


class UserBase(BaseModel):
    """User base schema."""
    email: EmailStr
    name: Optional[str] = None
    role: str = "viewer"


class UserCreate(UserBase):
    """User create schema."""
    password: str
    organization_id: UUID


class UserResponse(UserBase):
    """User response schema."""
    id: UUID
    organization_id: UUID
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# Detection Schemas
class DetectionRequest(BaseModel):
    """Detection request schema."""
    product_id: Optional[UUID] = None


class DetectionResult(BaseModel):
    """Detection result schema."""
    id: UUID
    image_url: Optional[str]
    classification: str
    confidence: float
    details: Dict[str, Any] = {}
    processed_at: datetime
    
    class Config:
        from_attributes = True


class BatchDetectionRequest(BaseModel):
    """Batch detection request schema."""
    images: List[Dict[str, str]]  # url or base64
    callback_url: Optional[str] = None


class BatchJobResponse(BaseModel):
    """Batch job response schema."""
    job_id: UUID
    status: str
    total_images: int
    created_at: datetime


# Batch Schemas
class BatchBase(BaseModel):
    """Batch base schema."""
    batch_number: str
    product_id: UUID
    manufacturing_date: date
    expiry_date: date
    quantity: Optional[int] = None


class BatchCreate(BatchBase):
    """Batch create schema."""
    initial_metrics: Optional[Dict[str, Any]] = None


class BatchUpdate(BaseModel):
    """Batch update schema."""
    status: Optional[str] = None
    notes: Optional[str] = None


class BatchResponse(BatchBase):
    """Batch response schema."""
    id: UUID
    status: str
    quality_score: Optional[float]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class QualityMetricResponse(BaseModel):
    """Quality metric response schema."""
    id: UUID
    metric_name: str
    value: float
    unit: Optional[str]
    threshold_min: Optional[float]
    threshold_max: Optional[float]
    is_anomaly: bool
    recorded_at: datetime
    
    class Config:
        from_attributes = True


# Report Schemas
class ReportCreate(BaseModel):
    """Report create schema."""
    type: str = Field(..., pattern="^(compliance|quality|detection|audit)$")
    from_date: date
    to_date: date
    format: str = "pdf"


class ReportResponse(BaseModel):
    """Report response schema."""
    id: UUID
    type: str
    title: str
    status: str
    format: str
    from_date: date
    to_date: date
    file_url: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


# Pagination
class PaginationMeta(BaseModel):
    """Pagination metadata."""
    page: int
    limit: int
    total: int
    pages: int
