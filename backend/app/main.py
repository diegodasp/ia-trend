from fastapi import FastAPI, WebSocket, Request, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.database.database import engine, Base, SessionLocal

from app.models.company import Company
from app.models.user import User
from app.models.contact import Contact
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.kanban_stage import KanbanStage
from app.models.quick_reply import QuickReply

from app.api.company_routes import router as company_router
from app.api.user_routes import router as user_router
from app.api.contact_routes import router as contact_router
from app.api.conversation_routes import router as conversation_router
from app.api.message_routes import router as message_router
from app.api.kanban_stage_routes import router as kanban_stage_router
from app.api.quick_reply_routes import router as quick_reply_router

from app.websocket.chat_socket import connect, disconnect


app = FastAPI(title="RSP SmartChat API", root_path="/api")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Criar tabelas
Base.metadata.create_all(bind=engine)

# Rotas
app.include_router(company_router)
app.include_router(user_router)
app.include_router(contact_router)
app.include_router(conversation_router)
app.include_router(message_router)
app.include_router(kanban_stage_router)
app.include_router(quick_reply_router)


@app.get("/")
def home():
    return {"status": "RSP IA-Trend API online"}


# 🔥 WEBHOOK WAHA (AGORA SALVANDO NO BANCO)
@app.post("/webhook")
async def webhook(request: Request):
    data = await request.json()

    print("📩 RECEBIDO DO WAHA:")
    print(data)

    payload = data.get("payload", {})
    phone = payload.get("from")
    body = payload.get("body")

    if not phone or not body:
        return {"status": "ignored"}

    db = SessionLocal()

    try:
        # 1️⃣ Buscar ou criar contato
        contact = db.query(Contact).filter(Contact.phone == phone).first()

        if not contact:
            contact = Contact(
                name=phone,
                phone=phone,
                company_id=1
            )
            db.add(contact)
            db.commit()
            db.refresh(contact)

        # 2️⃣ Buscar ou criar conversa
        conversation = db.query(Conversation).filter(
            Conversation.contact_id == contact.id
        ).first()

        if not conversation:
            conversation = Conversation(
                contact_id=contact.id,
                company_id=1
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)

        # 3️⃣ Salvar mensagem
        message = Message(
            conversation_id=conversation.id,
            content=body,
            sender="contact",
            is_read=False
        )

        db.add(message)
        db.commit()

        print("✅ Mensagem salva no banco!")

    except Exception as e:
        print("❌ ERRO AO SALVAR:", e)

    finally:
        db.close()

    return {"status": "ok"}


# 🔌 WEBSOCKET
@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    await connect(websocket)

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        print("🔴 Cliente desconectado")
        disconnect(websocket)
    except Exception as e:
        print("❌ Erro no WebSocket:", e)
        disconnect(websocket)