from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, ConfigDict
from app.models.models import UserRole, EntityType, TaskType, TaskFrequency, TaskPriority, TaskStatus


# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    full_name: str


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    role: UserRole
    is_active: bool
    created_at: datetime


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshTokenRequest(BaseModel):
    refresh_token: str


# Client Schemas
class ClientBase(BaseModel):
    company_name: str = Field(..., min_length=1, max_length=255)
    gstin: Optional[str] = Field(None, pattern=r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$")
    pan: Optional[str] = Field(None, pattern=r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$")
    entity_type: EntityType
    contact_person: str
    contact_email: EmailStr
    contact_phone: Optional[str] = None
    address: Optional[str] = None


class ClientCreate(ClientBase):
    pass


class ClientUpdate(BaseModel):
    company_name: Optional[str] = None
    gstin: Optional[str] = None
    pan: Optional[str] = None
    entity_type: Optional[EntityType] = None
    contact_person: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None


class ClientResponse(ClientBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    created_by: UUID
    created_at: datetime
    updated_at: datetime


# Task Schemas
class TaskBase(BaseModel):
    task_type: TaskType
    task_name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    due_date: datetime
    frequency: TaskFrequency = TaskFrequency.ONE_TIME
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.PENDING


class TaskCreate(TaskBase):
    client_id: UUID
    assigned_to: Optional[UUID] = None


class TaskUpdate(BaseModel):
    task_name: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    frequency: Optional[TaskFrequency] = None
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    assigned_to: Optional[UUID] = None


class TaskStatusUpdate(BaseModel):
    status: TaskStatus


class TaskResponse(TaskBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    client_id: UUID
    assigned_to: Optional[UUID]
    completed_at: Optional[datetime]
    reminder_sent: bool
    created_at: datetime
    updated_at: datetime


class TaskWithClient(TaskResponse):
    client_name: Optional[str] = None
    assigned_to_name: Optional[str] = None


# Audit Log Schemas
class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    user_id: UUID
    action: str
    entity_type: str
    entity_id: UUID
    changes: Optional[dict]
    created_at: datetime


# Settings Schemas
class SettingsBase(BaseModel):
    theme: str = "light"
    primary_color: str = "#0ea5e9"


class SMTPConfig(BaseModel):
    smtp_host: str
    smtp_port: int
    smtp_user: EmailStr
    smtp_password: str


class SettingsUpdate(SettingsBase):
    smtp_config: Optional[SMTPConfig] = None


class SettingsResponse(SettingsBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    user_id: UUID
    smtp_configured: bool
    created_at: datetime


# Analytics Schemas
class HeatmapData(BaseModel):
    date: str
    completed: int
    overdue: int
    pending: int


class StaffLoadData(BaseModel):
    staff_id: UUID
    staff_name: str
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    overdue_tasks: int


class LiquidityRiskData(BaseModel):
    month: str
    penalty_amount: float
    task_count: int


class AnalyticsQueryRequest(BaseModel):
    query: str


class AnalyticsQueryResponse(BaseModel):
    columns: List[str]
    rows: List[dict]


# AI Chat Schemas
class ChatMessageRequest(BaseModel):
    message: str


class ChatMessageResponse(BaseModel):
    message: str
    response: str
    query_result: Optional[dict] = None


# Reminder Schemas
class ReminderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    task_id: UUID
    generated_content: Optional[str]
    is_approved: bool
    sent_at: Optional[datetime]
    created_at: datetime


class ReminderGenerateRequest(BaseModel):
    task_ids: List[UUID]


class ReminderSendRequest(BaseModel):
    reminder_id: UUID
