from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship

from app.database.database import Base


class KanbanStage(Base):

    __tablename__ = "kanban_stages"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String)

    order = Column(Integer)

    company_id = Column(Integer, ForeignKey("companies.id"))

    company = relationship("Company")