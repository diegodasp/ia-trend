from pydantic import BaseModel


class MessageCreate(BaseModel):
    content: str
    sender: str
    conversation_id: int