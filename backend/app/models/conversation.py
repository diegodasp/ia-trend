from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy import DateTime, String

from app.database.database import Base



class Conversation(Base):

    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)

    contact_id = Column(Integer, ForeignKey("contacts.id"))

    company_id = Column(Integer, ForeignKey("companies.id"))

    stage_id = Column(Integer, ForeignKey("kanban_stages.id"))

    contact = relationship("Contact")

    stage = relationship("KanbanStage")

    # 🔥 NOVO — relacionamento com empresa
    company = relationship("Company")

    followup_at = Column(DateTime, nullable=True)

    followup_note = Column(String, nullable=True)

    connection_id = Column(Integer, ForeignKey("connections.id"))

    connection = relationship("Connection")