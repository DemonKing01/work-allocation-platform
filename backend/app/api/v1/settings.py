from uuid import UUID
import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.core.security import get_current_user
from app.models.models import User, UserRole, UserSettings
from app.schemas.schemas import SettingsUpdate, SettingsResponse, SMTPConfig
from app.utils.validators import encrypt_smtp_password, decrypt_smtp_password

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get("", response_model=SettingsResponse)
async def get_settings(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get user settings"""
    result = await db.execute(
        select(UserSettings).where(UserSettings.user_id == current_user["id"])
    )
    settings = result.scalar_one_or_none()
    
    if not settings:
        # Create default settings
        settings = UserSettings(
            user_id=current_user["id"],
        )
        db.add(settings)
        await db.commit()
        await db.refresh(settings)
    
    return SettingsResponse(
        id=settings.id,
        user_id=settings.user_id,
        theme=settings.theme,
        primary_color=settings.primary_color,
        smtp_configured=bool(settings.smtp_encrypted),
        created_at=settings.created_at,
    )


@router.put("", response_model=SettingsResponse)
async def update_settings(
    settings_data: SettingsUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Update user settings"""
    result = await db.execute(
        select(UserSettings).where(UserSettings.user_id == current_user["id"])
    )
    settings = result.scalar_one_or_none()
    
    if not settings:
        # Create new settings
        settings = UserSettings(
            user_id=current_user["id"],
        )
        db.add(settings)
    
    # Update basic settings
    if settings_data.theme:
        settings.theme = settings_data.theme
    if settings_data.primary_color:
        settings.primary_color = settings_data.primary_color
    
    # Update SMTP config if provided
    if settings_data.smtp_config:
        smtp_config = {
            "smtp_host": settings_data.smtp_config.smtp_host,
            "smtp_port": settings_data.smtp_config.smtp_port,
            "smtp_user": settings_data.smtp_config.smtp_user,
            "smtp_password": settings_data.smtp_config.smtp_password,
        }
        settings.smtp_encrypted = encrypt_smtp_password(json.dumps(smtp_config))
    
    await db.commit()
    await db.refresh(settings)
    
    return SettingsResponse(
        id=settings.id,
        user_id=settings.user_id,
        theme=settings.theme,
        primary_color=settings.primary_color,
        smtp_configured=bool(settings.smtp_encrypted),
        created_at=settings.created_at,
    )


@router.post("/smtp", response_model=SettingsResponse)
async def configure_smtp(
    smtp_config: SMTPConfig,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Configure SMTP credentials (encrypted)"""
    result = await db.execute(
        select(UserSettings).where(UserSettings.user_id == current_user["id"])
    )
    settings = result.scalar_one_or_none()
    
    if not settings:
        settings = UserSettings(
            user_id=current_user["id"],
        )
        db.add(settings)
    
    # Encrypt and save SMTP config
    smtp_data = {
        "smtp_host": smtp_config.smtp_host,
        "smtp_port": smtp_config.smtp_port,
        "smtp_user": smtp_config.smtp_user,
        "smtp_password": smtp_config.smtp_password,
    }
    settings.smtp_encrypted = encrypt_smtp_password(json.dumps(smtp_data))
    
    await db.commit()
    await db.refresh(settings)
    
    return SettingsResponse(
        id=settings.id,
        user_id=settings.user_id,
        theme=settings.theme,
        primary_color=settings.primary_color,
        smtp_configured=bool(settings.smtp_encrypted),
        created_at=settings.created_at,
    )
