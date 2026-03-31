from fastapi import Header, HTTPException

def get_company_id(x_company_id: int = Header(...)):

    if not x_company_id:
        raise HTTPException(status_code=400, detail="Company ID required")

    return x_company_id