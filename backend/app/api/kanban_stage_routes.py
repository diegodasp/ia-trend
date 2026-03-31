from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.kanban_stage import KanbanStage
from app.schemas.kanban_stage_schema import KanbanStageCreate

router = APIRouter()


@router.post("/kanban-stages")
def create_stage(stage: KanbanStageCreate, db: Session = Depends(get_db)):

    new_stage = KanbanStage(
        name=stage.name,
        order=stage.order,
        company_id=stage.company_id
    )

    db.add(new_stage)
    db.commit()
    db.refresh(new_stage)

    return new_stage


@router.get("/kanban-stages")
def list_stages(company_id: int, db: Session = Depends(get_db)):

    stages = db.query(KanbanStage).filter(
        KanbanStage.company_id == company_id
    ).order_by(KanbanStage.order).all()

    return stages