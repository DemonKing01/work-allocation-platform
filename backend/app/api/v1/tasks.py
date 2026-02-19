from typing import List, Optional
from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.database import get_db
from app.core.security import get_current_user
from app.models.models import User, UserRole, Client, ComplianceTask, TaskStatus
from app.schemas.schemas import (
    TaskCreate,
    TaskUpdate,
    TaskStatusUpdate,
    TaskResponse,
    TaskWithClient,
)
from app.services.audit_service import create_audit_log

router = APIRouter(prefix="/tasks", tags=["Tasks"])


def require_admin_or_staff(current_user: dict = Depends(get_current_user)):
    """Ensure user is admin or staff"""
    if current_user["role"] not in [UserRole.ADMIN, UserRole.STAFF]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin or staff can manage tasks",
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


@router.get("", response_model=List[TaskWithClient])
async def list_tasks(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[TaskStatus] = None,
    task_type: Optional[str] = None,
    priority: Optional[str] = None,
    assigned_to: Optional[UUID] = None,
    client_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all tasks with optional filters"""
    query = (
        select(ComplianceTask)
        .options(selectinload(ComplianceTask.client))
        .options(selectinload(ComplianceTask.assigned_to_user))
    )
    
    if status:
        query = query.where(ComplianceTask.status == status)
    if task_type:
        query = query.where(ComplianceTask.task_type == task_type)
    if priority:
        query = query.where(ComplianceTask.priority == priority)
    if assigned_to:
        query = query.where(ComplianceTask.assigned_to == assigned_to)
    if client_id:
        query = query.where(ComplianceTask.client_id == client_id)
    
    query = query.order_by(ComplianceTask.due_date.asc()).offset(skip).limit(limit)
    result = await db.execute(query)
    tasks = result.scalars().all()
    
    # Transform to include client name
    task_list = []
    for task in tasks:
        task_dict = TaskWithClient(
            id=task.id,
            client_id=task.client_id,
            task_type=task.task_type,
            task_name=task.task_name,
            description=task.description,
            due_date=task.due_date,
            frequency=task.frequency,
            priority=task.priority,
            status=task.status,
            assigned_to=task.assigned_to,
            completed_at=task.completed_at,
            reminder_sent=task.reminder_sent,
            created_at=task.created_at,
            updated_at=task.updated_at,
            client_name=task.client.company_name if task.client else None,
            assigned_to_name=task.assigned_to_user.full_name if task.assigned_to_user else None,
        )
        task_list.append(task_dict)
    
    return task_list


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_data: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_admin_or_staff),
):
    """Create a new compliance task"""
    # Verify client exists
    result = await db.execute(select(Client).where(Client.id == task_data.client_id))
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found",
        )
    
    # Verify assigned_to user exists if provided
    if task_data.assigned_to:
        result = await db.execute(select(User).where(User.id == task_data.assigned_to))
        assigned_user = result.scalar_one_or_none()
        
        if not assigned_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assigned user not found",
            )
    
    # Create task
    task = ComplianceTask(
        client_id=task_data.client_id,
        task_type=task_data.task_type,
        task_name=task_data.task_name,
        description=task_data.description,
        due_date=task_data.due_date,
        frequency=task_data.frequency,
        priority=task_data.priority,
        status=task_data.status,
        assigned_to=task_data.assigned_to,
    )
    db.add(task)
    await db.flush()
    
    # Create audit log
    await create_audit_log(
        db=db,
        user_id=current_user["id"],
        action="create",
        entity_type="task",
        entity_id=task.id,
        changes={"new": task_data.model_dump()},
    )
    
    await db.commit()
    
    return task


@router.get("/{task_id}", response_model=TaskWithClient)
async def get_task(
    task_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get task by ID"""
    result = await db.execute(
        select(ComplianceTask)
        .options(selectinload(ComplianceTask.client))
        .options(selectinload(ComplianceTask.assigned_to_user))
        .where(ComplianceTask.id == task_id)
    )
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    
    return TaskWithClient(
        id=task.id,
        client_id=task.client_id,
        task_type=task.task_type,
        task_name=task.task_name,
        description=task.description,
        due_date=task.due_date,
        frequency=task.frequency,
        priority=task.priority,
        status=task.status,
        assigned_to=task.assigned_to,
        completed_at=task.completed_at,
        reminder_sent=task.reminder_sent,
        created_at=task.created_at,
        updated_at=task.updated_at,
        client_name=task.client.company_name if task.client else None,
        assigned_to_name=task.assigned_to_user.full_name if task.assigned_to_user else None,
    )


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: UUID,
    task_data: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_admin_or_staff),
):
    """Update a task"""
    result = await db.execute(select(ComplianceTask).where(ComplianceTask.id == task_id))
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    
    # Store old values for audit
    old_values = {
        "status": task.status.value,
        "priority": task.priority.value,
        "assigned_to": str(task.assigned_to) if task.assigned_to else None,
    }
    
    # Update fields
    update_data = task_data.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(task, field, value)
    
    # Create audit log
    await create_audit_log(
        db=db,
        user_id=current_user["id"],
        action="update",
        entity_type="task",
        entity_id=task.id,
        changes={"old": old_values, "new": update_data},
    )
    
    await db.commit()
    
    return task


@router.patch("/{task_id}/status", response_model=TaskResponse)
async def update_task_status(
    task_id: UUID,
    status_data: TaskStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_admin_or_staff),
):
    """Update task status"""
    result = await db.execute(select(ComplianceTask).where(ComplianceTask.id == task_id))
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    
    # Store old status for audit
    old_status = task.status
    
    # Update status
    task.status = status_data.status
    
    # Set completed_at if completing
    if status_data.status == TaskStatus.COMPLETED:
        task.completed_at = datetime.utcnow()
    elif status_data.status in [TaskStatus.PENDING, TaskStatus.IN_PROGRESS]:
        task.completed_at = None
    
    # Create audit log
    await create_audit_log(
        db=db,
        user_id=current_user["id"],
        action="status_change",
        entity_type="task",
        entity_id=task.id,
        changes={
            "old_status": old_status.value,
            "new_status": status_data.status.value,
        },
    )
    
    await db.commit()
    
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_admin),
):
    """Delete a task"""
    result = await db.execute(select(ComplianceTask).where(ComplianceTask.id == task_id))
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    
    # Create audit log before deletion
    await create_audit_log(
        db=db,
        user_id=current_user["id"],
        action="delete",
        entity_type="task",
        entity_id=task.id,
        changes={"deleted": task.task_name},
    )
    
    await db.delete(task)
    await db.commit()
    
    return None


@router.post("/sync-analytics")
async def sync_analytics(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Sync tasks to DuckDB for analytics"""
    from app.services.analytics_service import duckdb_service
    
    # Get all tasks with client and user info
    result = await db.execute(
        select(ComplianceTask)
        .options(selectinload(ComplianceTask.client))
        .options(selectinload(ComplianceTask.assigned_to_user))
    )
    tasks = result.scalars().all()
    
    # Transform to analytics format
    tasks_data = []
    for task in tasks:
        tasks_data.append({
            "id": str(task.id),
            "client_id": str(task.client_id),
            "client_name": task.client.company_name if task.client else "",
            "task_type": task.task_type.value,
            "task_name": task.task_name,
            "due_date": task.due_date,
            "frequency": task.frequency.value,
            "priority": task.priority.value,
            "status": task.status.value,
            "assigned_to": str(task.assigned_to) if task.assigned_to else None,
            "assigned_to_name": task.assigned_to_user.full_name if task.assigned_to_user else None,
            "completed_at": task.completed_at,
            "created_at": task.created_at,
        })
    
    # Sync to DuckDB
    duckdb_service.sync_tasks(tasks_data)
    
    return {"message": f"Synced {len(tasks_data)} tasks to analytics"}
