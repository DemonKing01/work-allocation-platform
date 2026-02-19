from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.core.security import get_current_user
from app.models.models import ChatMessage
from app.schemas.schemas import ChatMessageRequest, ChatMessageResponse
from app.services.ai_service import ai_service

router = APIRouter(prefix="/ai", tags=["AI Chat"])


@router.post("/chat", response_model=ChatMessageResponse)
async def send_chat_message(
    message_data: ChatMessageRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Send a message to the AI chat"""
    # Get chat history for context
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.user_id == current_user["id"])
        .order_by(ChatMessage.created_at.desc())
        .limit(10)
    )
    history = result.scalars().all()
    
    # Process message with AI
    result = await ai_service.chat(
        message=message_data.message,
        context={"user_id": current_user["id"]},
    )
    
    # Save chat message
    chat_message = ChatMessage(
        user_id=current_user["id"],
        message=message_data.message,
        response=result.get("response"),
        query_result=result.get("query_result"),
    )
    db.add(chat_message)
    await db.commit()
    
    return ChatMessageResponse(
        message=message_data.message,
        response=result.get("response"),
        query_result=result.get("query_result"),
    )


@router.get("/chat/history", response_model=List[ChatMessageResponse])
async def get_chat_history(
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get chat history"""
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.user_id == current_user["id"])
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
    )
    messages = result.scalars().all()
    
    return [
        ChatMessageResponse(
            message=msg.message,
            response=msg.response,
            query_result=msg.query_result,
        )
        for msg in messages
    ]
