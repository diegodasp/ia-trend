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
from app.api.connections import router as connections_router
from datetime import datetime, timezone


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
app.include_router(connections_router)
app.include_router(connections_router, prefix="/api")

@app.get("/")
def home():
    return {"status": "RSP IA-Trend API online"}


# 🔥 WEBHOOK WAHA (AGORA SALVANDO NO BANCO)
@app.post("/webhook")
async def webhook(request: Request):
    data = await request.json()

    print("📩 RECEBIDO DO WAHA:")
    print(data)

    payload = data.get("payload") or data

    raw_phone = payload.get("from")

    if not raw_phone:
        print("⚠️ Evento ignorado - sem from")
        return {"status": "ignored"}

    # 🔥 valida se é usuário (evita grupo e eventos errados)
    if "@c.us" not in raw_phone:
        print("⚠️ Ignorado - não é usuário:", raw_phone)
        return {"status": "ignored"}

    # 🔥 limpar telefone
    phone = raw_phone.split("@")[0]

    print("📞 TELEFONE EXTRAÍDO:", phone)

    # 🔥 body pode ser vazio (mídia)
    body = payload.get("body") or ""

    db = SessionLocal()

    try:
        # 1️⃣ Buscar ou criar contato
        contact = db.query(Contact).filter(Contact.phone == phone).first()

        if not contact:
            contact = Contact(
                name=f"Cliente {phone[-4:]}",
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


        has_media = payload.get("hasMedia", False)
        media = payload.get("media", {})

        if has_media and media:
            raw_url = media.get("url")

            # 🔥 corrigir localhost → domínio real
            content = raw_url.replace(
                "http://localhost:3000",
                "https://trend.rspdataanalysis.com.br/waha"
            )

        else:
            content = body

        # 3️⃣ Salvar mensagem
        message = Message(
            conversation_id=conversation.id,
            content=content,
            sender="client",
            is_read=False,
            created_at=datetime.now(timezone.utc)
        )

        print("📥 RECEBENDO MENSAGEM:", content)
        print("📅 TIMESTAMP:", datetime.now(timezone.utc))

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


@app.get("/fix-contacts")
def fix_contacts():
    db = SessionLocal()

    try:
        contacts = db.query(Contact).all()

        for contact in contacts:

            raw_phone = contact.phone

            # Ignorar lixo
            if "broadcast" in raw_phone or "@g.us" in raw_phone:
                continue

            # Limpar telefone
            clean_phone = raw_phone.split("@")[0]

            # Atualizar telefone
            contact.phone = clean_phone

            # Atualizar nome
            contact.name = f"Cliente {clean_phone[-4:]}"

        db.commit()

        return {"status": "ok", "message": "Contatos corrigidos"}

    except Exception as e:
        return {"status": "error", "detail": str(e)}

    finally:
        db.close()

from fastapi.responses import FileResponse

@app.get("/qr-image")
def get_qr_image():
    path = "/app/waha/qr.png"  # ajuste se necessário

    return FileResponse(path, media_type="image/png")