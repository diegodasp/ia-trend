from sqlalchemy import Column, Integer, String, ForeignKey
from app.database.database import Base


class QuickReply(Base):

    __tablename__ = "quick_replies"

    id = Column(Integer, primary_key=True, index=True)

    shortcut = Column(String, index=True)

    message = Column(String)

    company_id = Column(Integer, ForeignKey("companies.id"))