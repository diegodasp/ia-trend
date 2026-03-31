from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship

from app.database.database import Base


class Contact(Base):
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String)

    phone = Column(String, index=True)

    company_id = Column(Integer, ForeignKey("companies.id"))

    company = relationship("Company")