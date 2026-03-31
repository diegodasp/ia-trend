from pydantic import BaseModel


class KanbanStageCreate(BaseModel):

    name: str
    order: int
    company_id: int


class KanbanStageResponse(BaseModel):

    id: int
    name: str
    order: int
    company_id: int

    class Config:
        orm_mode = True