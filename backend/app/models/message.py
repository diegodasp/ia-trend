from sqlalchemy import Column, Integer, String, ForeignKey, Boolean, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.database import Base


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)

    content = Column(String)

    sender = Column(String)

    is_read = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    conversation_id = Column(Integer, ForeignKey("conversations.id"))

    conversation = relationship("Conversation")

    # 🔥 NOVOS CAMPOS (MÍDIA)
    message_type = Column(String, default="text")

    media_url = Column(String, nullable=True)
    media_mimetype = Column(String, nullable=True)
    media_filename = Column(String, nullable=True)
    media_error = Column(String, nullable=True)
    media_status = Column(String, default="none")

    external_message_id = Column(String, nullable=True)