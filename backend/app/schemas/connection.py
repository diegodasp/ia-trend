from pydantic import BaseModel
from typing import Optional


class ConnectionCreate(BaseModel):
    company_id: int
    name: str
    type: str  # "qr" ou "api"
    session_name: Optional[str] = None
    api_token: Optional[str] = None
    phone_number_id: Optional[str] = None
    status: Optional[str] = "disconnected"


class ConnectionResponse(BaseModel):
    id: int
    company_id: int
    name: str
    type: str
    session_name: Optional[str] = None
    api_token: Optional[str] = None
    phone_number_id: Optional[str] = None
    status: Optional[str] = None

    class Config:
        from_attributes = True