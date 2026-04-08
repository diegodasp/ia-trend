from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import SessionLocal
from app.models.contact import Contact
from app.schemas.contact_schema import ContactCreate

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/contacts")
def create_contact(contact: ContactCreate, db: Session = Depends(get_db)):

    new_contact = Contact(
        name=contact.name,
        phone=contact.phone,
        company_id=contact.company_id
    )

    db.add(new_contact)
    db.commit()
    db.refresh(new_contact)

    return new_contact


@router.get("/contacts")
def list_contacts(db: Session = Depends(get_db)):
    return db.query(Contact).all()


@router.put("/contacts/{contact_id}")
def update_contact(
    contact_id: int,
    data: dict,
    db: Session = Depends(get_db)
):
    contact = db.query(Contact).filter(Contact.id == contact_id).first()

    if not contact:
        return {"error": "Contact not found"}

    # Atualiza nome se enviado
    if "name" in data:
        contact.name = data["name"]

    db.commit()
    db.refresh(contact)

    return {
        "id": contact.id,
        "name": contact.name,
        "phone": contact.phone
    }