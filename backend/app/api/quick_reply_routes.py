from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.quick_reply import QuickReply
from app.core.company_context import get_company_id

router = APIRouter(prefix="/quick-replies", tags=["Quick Replies"])


@router.post("/")
def create_quick_reply(
    shortcut: str,
    message: str,
    company_id: int = Depends(get_company_id),
    db: Session = Depends(get_db)
):

    quick = QuickReply(
        shortcut=shortcut,
        message=message,
        company_id=company_id
    )

    db.add(quick)
    db.commit()
    db.refresh(quick)

    return quick


@router.get("/")
def list_quick_replies(
    company_id: int = Depends(get_company_id),
    db: Session = Depends(get_db)
):

    replies = db.query(QuickReply).filter(
        QuickReply.company_id == company_id
    ).all()

    return replies