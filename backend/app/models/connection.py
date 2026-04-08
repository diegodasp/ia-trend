from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship

from app.database.database import Base


class Connection(Base):

    __tablename__ = "connections"

    id = Column(Integer, primary_key=True, index=True)

    company_id = Column(Integer, ForeignKey("companies.id"))

    name = Column(String, nullable=False)  # Ex: "WhatsApp Vendas"

    type = Column(String, nullable=False)  # "qr" ou "api"

    session_name = Column(String, nullable=True)  # WAHA (default, vendas, etc)

    api_token = Column(String, nullable=True)  # Meta API token

    phone_number_id = Column(String, nullable=True)  # Meta

    status = Column(String, default="disconnected")

    company = relationship("Company")