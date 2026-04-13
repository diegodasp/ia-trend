from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
import requests
import base64
import time

from app.database.database import SessionLocal
from app.models.connection import Connection
from app.models.company import Company
from app.schemas.connection_schema import ConnectionCreate, ConnectionResponse

router = APIRouter()

# 🔹 CONFIG WAHA
WAHA_URL = "http://waha:3000"
WAHA_API_KEY = "super123"


# 🔹 conexão com banco
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# 🔹 CRIAR CONEXÃO
@router.post("/connections", response_model=ConnectionResponse)
def create_connection(payload: ConnectionCreate, db: Session = Depends(get_db)):

    company = db.query(Company).filter(Company.id == payload.company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Empresa não encontrada")

    connection = Connection(
        company_id=payload.company_id,
        name=payload.name,
        type=payload.type,
        session_name=f"empresa_{payload.company_id}",
        api_token=payload.api_token,
        phone_number_id=payload.phone_number_id,
        status=payload.status or "disconnected"
    )

    db.add(connection)
    db.commit()
    db.refresh(connection)

    return connection


# 🔹 LISTAR CONEXÕES
@router.get("/connections", response_model=list[ConnectionResponse])
def list_connections(company_id: int = Query(...), db: Session = Depends(get_db)):

    connections = db.query(Connection).filter(
        Connection.company_id == company_id
    ).all()

    return connections


# 🔹 STATUS DO WAHA
@router.get("/connections/status")
def get_waha_status():
    try:
        response = requests.get(
            f"{WAHA_URL}/api/sessions",
            headers={"X-Api-Key": WAHA_API_KEY},
            timeout=10
        )

        data = response.json()

        if isinstance(data, list) and len(data) > 0:
            return {
                "status": data[0]["status"],
                "session": data[0]["name"]
            }

        return {"status": "DISCONNECTED"}

    except Exception as e:
        return {
            "status": "ERROR",
            "detail": str(e)
        }


# 🔹 START SESSÃO WAHA
@router.post("/connections/start")
def start_waha_session(company_id: int):

    session_name = f"empresa_{company_id}"
    headers = {"X-Api-Key": WAHA_API_KEY}

    try:
        # parar se existir
        try:
            requests.post(
                f"{WAHA_URL}/api/sessions/{session_name}/stop",
                headers=headers,
                timeout=5
            )
        except:
            pass

        time.sleep(1)

        # iniciar sessão
        response = requests.post(
            f"{WAHA_URL}/api/sessions/start",
            json={"name": session_name},
            headers=headers,
            timeout=10
        )

        return response.json()

    except Exception as e:
        return {"error": str(e)}

@router.get("/connections/qr")
def get_qr(company_id: int):

    session_name = f"empresa_{company_id}"
    headers = {"X-Api-Key": WAHA_API_KEY}

    try:
        # 🔹 1. buscar sessões
        response = requests.get(
            f"{WAHA_URL}/api/sessions",
            headers=headers,
            timeout=10
        )

        try:
            sessions = response.json()
        except:
            return {
                "status": "ERROR",
                "qr": None,
                "error": "WAHA retornou resposta inválida"
            }

        # 🔥 proteção total
        if not isinstance(sessions, list):
            return {
                "status": "ERROR",
                "qr": None,
                "error": f"WAHA inválido: {sessions}"
            }

        session = next(
            (s for s in sessions if s.get("name") == session_name),
            None
        )

        if not session:
            return {"status": "NOT_FOUND", "qr": None}

        status = session.get("status")
        print("🔥 STATUS:", status)

        # 🔹 conectado
        if status == "WORKING":
            return {"status": "CONNECTED", "qr": None}

        # 🔹 se não está pronto pra QR
        if status not in ["SCAN_QR_CODE", "STARTING"]:
            return {"status": status, "qr": None}

        # 🔥 NOVO WAHA → tenta screenshot
        qr_response = requests.get(
            f"{WAHA_URL}/api/screenshot",
            params={"session": session_name},
            headers=headers,
            timeout=10
        )

        # 🔥 fallback se vier erro
        if qr_response.status_code != 200:
            print("⚠️ screenshot falhou:", qr_response.text)
            return {
                "status": status,
                "qr": None
            }

        if not qr_response.content:
            return {
                "status": status,
                "qr": None
            }

        qr_base64 = base64.b64encode(qr_response.content).decode("utf-8")

        return {
            "status": status,
            "qr": f"data:image/png;base64,{qr_base64}"
        }

    except Exception as e:
        return {
            "status": "ERROR",
            "qr": None,
            "error": str(e)
        }