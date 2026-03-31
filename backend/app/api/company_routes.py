from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.company import Company
from app.schemas.company_schema import CompanyCreate
from app.core.company_context import get_company_id

router = APIRouter()


# Criar empresa
@router.post("/companies")
def create_company(company: CompanyCreate, db: Session = Depends(get_db)):

    new_company = Company(
        name=company.name,
        slug=company.slug
    )

    db.add(new_company)
    db.commit()
    db.refresh(new_company)

    return new_company


# Listar empresas
@router.get("/companies")
def list_companies(db: Session = Depends(get_db)):

    companies = db.query(Company).all()

    return companies


# Endpoint de teste do multiempresa
@router.get("/test-company")
def test_company(company_id: int = Depends(get_company_id)):
    return {"company_id": company_id}