from sqlalchemy import Column, Integer, String, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from app.database.database import Base


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)

    content = Column(String)

    sender = Column(String)

    is_read = Column(Boolean, default=False)

    conversation_id = Column(Integer, ForeignKey("conversations.id"))

    conversation = relationship("Conversation")