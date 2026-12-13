from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal
from app.models.conversation import Conversation, ConversationMessage

router = APIRouter(
    prefix="/conversations",
    tags=["Conversation History"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# GET: List all conversations
@router.get("/")
def list_conversations(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    conversations = (
        db.query(Conversation)
        .order_by(Conversation.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    results = []
    for conv in conversations:
        total_messages = (
            db.query(ConversationMessage)
            .filter(ConversationMessage.conversation_id == conv.id)
            .count()
        )
        results.append({
            "session_id": conv.session_id,
            "created_at": conv.created_at,
            "total_messages": total_messages,
        })

    return {
        "total_conversations": len(results),
        "skip": skip,
        "limit": limit,
        "conversations": results,
    }


# GET: Get conversation details
@router.get("/{session_id}")
def get_conversation(
    session_id: str,
    db: Session = Depends(get_db),
):
    conversation = (
        db.query(Conversation)
        .filter(Conversation.session_id == session_id)
        .first()
    )
    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    messages = (
        db.query(ConversationMessage)
        .filter(ConversationMessage.conversation_id == conversation.id)
        .order_by(ConversationMessage.id.asc())
        .all()
    )

    return {
        "session_id": conversation.session_id,
        "created_at": conversation.created_at,
        "total_messages": len(messages),
        "messages": [
            {
                "id": msg.id,
                "role": msg.role,
                "content": msg.content,
                "created_at": msg.created_at,
            }
            for msg in messages
        ],
    }


# DELETE: Delete a conversation and its messages
@router.delete("/{session_id}")
def delete_conversation(
    session_id: str,
    db: Session = Depends(get_db),
):
    conversation = (
        db.query(Conversation)
        .filter(Conversation.session_id == session_id)
        .first()
    )
    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    db.delete(conversation)
    db.commit()

    return {
        "message": "Conversation and associated messages deleted successfully",
        "session_id": session_id,
    }
