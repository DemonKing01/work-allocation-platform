from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.database import get_db
from app.core.security import get_current_user
from app.models.models import User, UserRole, Client
from app.schemas.schemas import ClientCreate, ClientUpdate, ClientResponse
from app.services.audit_service import create_audit_log
from app.utils.validators import validate_gstin, validate_pan, format_gstin, format_pan

router = APIRouter(prefix="/clients", tags=["Clients"])


def require_admin_or_staff(current_user: dict = Depends(get_current_user)):
    """Ensure user is admin or staff"""
    if current_user["role"] not in [UserRole.ADMIN, UserRole.STAFF]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin or staff can manage clients",
        )
    return current_user


def require_admin(current_user: dict = Depends(get_current_user)):
    """Ensure user is admin"""
    if current_user["role"] != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can perform this action",
        )
    return current_user


@router.get("", response_model=List[ClientResponse])
async def list_clients(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all clients"""
    query = select(Client)
    
    if search:
        query = query.where(
            Client.company_name.ilike(f"%{search}%") |
            Client.gstin.ilike(f"%{search}%") |
            Client.pan.ilike(f"%{search}%")
        )
    
    query = query.order_by(Client.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    clients = result.scalars().all()
    
    return clients


@router.post("", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
async def create_client(
    client_data: ClientCreate,
    db: AsyncSession = Depends(get_current_user),
    current_user: dict = Depends(require_admin_or_staff),
):
    """Create a new client"""
    # Validate GSTIN
    if client_data.gstin and not validate_gstin(client_data.gstin):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid GSTIN format",
        )
    
    # Validate PAN
    if client_data.pan and not validate_pan(client_data.pan):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PAN format",
        )
    
    # Format GSTIN and PAN
    gstin = format_gstin(client_data.gstin)
    pan = format_pan(client_data.pan)
    
    # Create client
    client = Client(
        company_name=client_data.company_name,
        gstin=gstin,
        pan=pan,
        entity_type=client_data.entity_type,
        contact_person=client_data.contact_person,
        contact_email=client_data.contact_email,
        contact_phone=client_data.contact_phone,
        address=client_data.address,
        created_by=current_user["id"],
    )
    db.add(client)
    await db.flush()
    
    # Create audit log
    await create_audit_log(
        db=db,
        user_id=current_user["id"],
        action="create",
        entity_type="client",
        entity_id=client.id,
        changes={"new": client_data.model_dump()},
    )
    
    await db.commit()
    
    return client


@router.get("/{client_id}", response_model=ClientResponse)
async def get_client(
    client_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get client by ID"""
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found",
        )
    
    return client


@router.put("/{client_id}", response_model=ClientResponse)
async def update_client(
    client_id: UUID,
    client_data: ClientUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_admin_or_staff),
):
    """Update a client"""
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found",
        )
    
    # Store old values for audit
    old_values = {
        "company_name": client.company_name,
        "gstin": client.gstin,
        "pan": client.pan,
    }
    
    # Update fields
    update_data = client_data.model_dump(exclude_unset=True)
    
    # Validate GSTIN if provided
    if "gstin" in update_data and update_data["gstin"]:
        if not validate_gstin(update_data["gstin"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid GSTIN format",
            )
        update_data["gstin"] = format_gstin(update_data["gstin"])
    
    # Validate PAN if provided
    if "pan" in update_data and update_data["pan"]:
        if not validate_pan(update_data["pan"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid PAN format",
            )
        update_data["pan"] = format_pan(update_data["pan"])
    
    for field, value in update_data.items():
        setattr(client, field, value)
    
    # Create audit log
    await create_audit_log(
        db=db,
        user_id=current_user["id"],
        action="update",
        entity_type="client",
        entity_id=client.id,
        changes={"old": old_values, "new": update_data},
    )
    
    await db.commit()
    
    return client


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_client(
    client_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_admin),
):
    """Delete a client"""
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found",
        )
    
    # Create audit log before deletion
    await create_audit_log(
        db=db,
        user_id=current_user["id"],
        action="delete",
        entity_type="client",
        entity_id=client.id,
        changes={"deleted": client.company_name},
    )
    
    await db.delete(client)
    await db.commit()
    
    return None
