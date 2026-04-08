from sqlalchemy import Column, Integer, String
from app.database.database import Base


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    slug = Column(String, unique=True, index=True)

    # 🔥 NOVO — tipo de conexão
    provider = Column(String, default="waha")  # waha ou api

    # 🔥 NOVO — sessão do WhatsApp (para WAHA multi conexão)
    whatsapp_session = Column(String, default="default")