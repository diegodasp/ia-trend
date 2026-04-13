from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import SessionLocal
from app.models.conversation import Conversation
from app.schemas.conversation_schema import ConversationCreate

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/conversations")
def create_conversation(conv: ConversationCreate, db: Session = Depends(get_db)):

    new_conv = Conversation(
        company_id=conv.company_id,
        contact_id=conv.contact_id
    )

    db.add(new_conv)
    db.commit()
    db.refresh(new_conv)

    return new_conv


@router.get("/conversations")
def list_conversations(db: Session = Depends(get_db)):
    return db.query(Conversation).all()

from app.models.message import Message
from app.models.contact import Contact


from app.core.company_context import get_company_id
from fastapi import Depends


from app.models.message import Message
from app.models.contact import Contact
from app.core.company_context import get_company_id
from sqlalchemy import func

@router.get("/inbox")
def inbox(
    company_id: int = Depends(get_company_id),
    db: Session = Depends(get_db)
):

    conversations = (
        db.query(
            Conversation.id,
            Conversation.contact_id,
            Conversation.stage_id,
            Contact.name,
            func.max(Message.id).label("last_message_id")
        )
        .outerjoin(Contact, Conversation.contact_id == Contact.id)
        .join(Message, Message.conversation_id == Conversation.id)
        .filter(Conversation.company_id == company_id)
        .group_by(
            Conversation.id,
            Conversation.contact_id,
            Conversation.stage_id,
            Contact.name
        )
        .order_by(func.max(Message.id).desc())
        .all()
    )

    result = []

    for conv in conversations:

        last_msg = db.query(Message).filter(
            Message.id == conv.last_message_id
        ).first()

        unread_count = db.query(Message).filter(
            Message.conversation_id == conv.id,
            Message.sender == "client",
            Message.is_read == False
        ).count()

        result.append({
            "id": conv.id,
            "contact_id": conv.contact_id,
            "stage_id": conv.stage_id if conv.stage_id else 1,
            "name": conv.name if conv.name else "Sem Nome",

            "last_message": {
                "content": last_msg.content if last_msg else "",
                "message_type": last_msg.message_type if last_msg else "text",
                "media_filename": last_msg.media_filename if last_msg else None
            },

            "unread_count": unread_count
        })

    return result


@router.patch("/conversations/{conversation_id}/move-stage")
def move_conversation_stage(
    conversation_id: int,
    stage_id: int,
    db: Session = Depends(get_db)
):

    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()

    if not conversation:
        return {"error": "Conversation not found"}

    conversation.stage_id = stage_id

    db.commit()
    db.refresh(conversation)

    return {
        "conversation_id": conversation.id,
        "new_stage_id": conversation.stage_id
    }

from datetime import datetime


@router.patch("/conversations/{conversation_id}/followup")
def set_followup(
    conversation_id: int,
    followup_at: str,
    followup_note: str,
    db: Session = Depends(get_db)
):

    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()

    if not conversation:
        return {"error": "Conversation not found"}

    conversation.followup_at = datetime.fromisoformat(followup_at)

    conversation.followup_note = followup_note

    db.commit()
    db.refresh(conversation)

    return {
        "conversation_id": conversation.id,
        "followup_at": conversation.followup_at,
        "followup_note": conversation.followup_note
    }

from sqlalchemy import func
from app.models.message import Message


@router.get("/unread-count")
def get_unread_counts(company_id: int, db: Session = Depends(get_db)):
    results = (
        db.query(
            Message.conversation_id,
            func.count(Message.id).label("unread_count")
        )
        .filter(
            Message.is_read == False,
            Message.sender == "client"
        )
        .group_by(Message.conversation_id)
        .all()
    )

    return [
        {
            "conversation_id": r.conversation_id,
            "unread_count": r.unread_count
        }
        for r in results
    ]