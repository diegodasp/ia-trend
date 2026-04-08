from app.models.message import Message
from datetime import datetime, timezone


def create_message(db, content, sender, conversation_id):

    is_read = True if sender == "agent" else False

    new_message = Message(
        content=content,
        sender=sender,
        is_read=is_read,
        conversation_id=conversation_id,
        created_at=datetime.now(timezone.utc)
    )

    db.add(new_message)
    db.commit()
    db.refresh(new_message)

    return new_message