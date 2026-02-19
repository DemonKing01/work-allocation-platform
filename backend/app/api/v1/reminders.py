from typing import List
from uuid import UUID
import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.database import get_db
from app.core.security import get_current_user
from app.models.models import User, UserRole, Reminder, ComplianceTask, Client, UserSettings
from app.schemas.schemas import (
    ReminderResponse,
    ReminderGenerateRequest,
    ReminderSendRequest,
)
from app.services.audit_service import create_audit_log
from app.services.email_service import generate_ai_reminder_content, send_reminder
from app.utils.validators import decrypt_smtp_password

router = APIRouter(prefix="/reminders", tags=["Reminders"])


def require_admin(current_user: dict = Depends(get_current_user)):
    """Ensure user is admin"""
    if current_user["role"] != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can manage reminders",
        )
    return current_user


@router.get("", response_model=List[ReminderResponse])
async def list_reminders(
    pending_only: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all reminders"""
    query = select(Reminder).order_by(Reminder.created_at.desc())
    
    if pending_only:
        query = query.where(Reminder.is_approved == False)
    
    result = await db.execute(query)
    reminders = result.scalars().all()
    
    return reminders


@router.post("/generate")
async def generate_reminders(
    request: ReminderGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_admin),
):
    """Generate AI-powered reminders for selected tasks"""
    generated = []
    
    for task_id in request.task_ids:
        # Get task with client
        result = await db.execute(
            select(ComplianceTask, Client)
            .join(Client, ComplianceTask.client_id == Client.id)
            .where(ComplianceTask.id == task_id)
        )
        row = result.first()
        
        if not row:
            continue
        
        task, client = row
        
        # Generate AI content
        content = await generate_ai_reminder_content(task, client)
        
        # Create reminder
        reminder = Reminder(
            task_id=task_id,
            generated_content=content,
        )
        db.add(reminder)
        generated.append(task.task_name)
    
    await db.commit()
    
    return {
        "message": f"Generated {len(generated)} reminders",
        "tasks": generated,
    }


@router.post("/{reminder_id}/send")
async def send_reminder_email(
    reminder_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_admin),
):
    """Approve and send a reminder email"""
    # Get user's SMTP config
    result = await db.execute(
        select(UserSettings).where(UserSettings.user_id == current_user["id"])
    )
    settings = result.scalar_one_or_none()
    
    if not settings or not settings.smtp_encrypted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="SMTP credentials not configured. Please configure SMTP in settings.",
        )
    
    # Decrypt SMTP password
    try:
        smtp_config = json.loads(decrypt_smtp_password(settings.smtp_encrypted))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid SMTP configuration",
        )
    
    # Send reminder
    success = await send_reminder(db, str(reminder_id), smtp_config)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send reminder email",
        )
    
    return {"message": "Reminder sent successfully"}
