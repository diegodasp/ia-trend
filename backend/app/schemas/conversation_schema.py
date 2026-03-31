from pydantic import BaseModel


class ConversationCreate(BaseModel):
    company_id: int
    contact_id: int