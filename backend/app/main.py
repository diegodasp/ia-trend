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

from fastapi.staticfiles import StaticFiles

WAHA_API_KEY = "super123"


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



@app.get("/")
def home():
    return {"status": "RSP IA-Trend API online"}

from fastapi import FastAPI, Request
...

app = FastAPI()

app.include_router(connections_router, prefix="/api")

import os
from fastapi.staticfiles import StaticFiles

os.makedirs("/app/uploads", exist_ok=True)

app.mount("/uploads", StaticFiles(directory="/app/uploads"), name="uploads")

# Rotas
app.include_router(company_router, prefix="/api")
app.include_router(user_router, prefix="/api")
app.include_router(contact_router, prefix="/api")
app.include_router(conversation_router, prefix="/api")
app.include_router(message_router, prefix="/api")
app.include_router(kanban_stage_router, prefix="/api")
app.include_router(quick_reply_router, prefix="/api")


# 🔥 COLOQUE AQUI
def detect_message_type(has_media, mimetype):
    if not has_media:
        return "text"

    if not mimetype:
        return "unknown"

    mimetype = mimetype.lower()

    if mimetype.startswith("image/"):
        return "image"
    if mimetype.startswith("audio/"):
        return "audio"
    if mimetype.startswith("video/"):
        return "video"
    if mimetype.startswith("application/"):
        return "document"

    return "unknown"


# 🔥 WEBHOOK WAHA (AGORA SALVANDO NO BANCO)
@app.post("/api/webhook")
async def webhook(request: Request):
    data = await request.json()

    print("📩 RECEBIDO DO WAHA:")
    print(data)

    payload = data.get("payload") or data

    raw_phone = payload.get("from")

    if not raw_phone:
        print("⚠️ Evento ignorado - sem from")
        return {"status": "ignored"}

    # 🔥 ignorar apenas status
    if raw_phone == "status@broadcast":
        print("⚠️ Ignorado - status:", raw_phone)
        return {"status": "ignored"}

    # 🔥 limpar telefone
    phone = raw_phone

    print("📞 TELEFONE EXTRAÍDO:", phone)

    # 🔥 body pode ser vazio (mídia)
    body = payload.get("body") or ""

    # 🔥 EXTRAÇÃO DE MÍDIA
    has_media = payload.get("hasMedia", False)
    media = payload.get("media") or {}

    mimetype = media.get("mimetype")
    media_url = media.get("url")
    media_filename = media.get("filename")
    media_error = media.get("error")

        # 🔥 CORREÇÃO CRÍTICA (DOCKER)
    if media_url and "localhost:3000" in media_url:
        print("⚠️ Ajustando URL do WAHA (localhost → waha)")
        media_url = media_url.replace("http://localhost:3000", "http://waha:3000")

    # 🔥 TIPO DA MENSAGEM
    message_type = detect_message_type(has_media, mimetype)

    # 🔥 STATUS DA MÍDIA
    media_status = "none"

    if has_media:
        if media_url:
            media_status = "available"
        elif media_error:
            media_status = "error"
        else:
            media_status = "missing"

    print("🧪 DEBUG MEDIA:")
    print("has_media:", has_media)
    print("mimetype:", mimetype)
    print("media_url:", media_url)
    print("message_type:", message_type)
    print("media_status:", media_status)

    

    import os
    import requests

    if has_media and media_url:
        print("🔥 ENTROU NO BLOCO DE DOWNLOAD")
        try:
            # 🔥 gerar extensão
            ext = mimetype.split("/")[-1] if mimetype else "bin"

            # 🔥 nome do arquivo único
            import re
            from uuid import uuid4

            raw_id = payload.get("id") or str(uuid4())
            safe_id = re.sub(r"[^a-zA-Z0-9._-]", "_", raw_id)

            filename = f"{safe_id}.{ext}"

            # 🔥 pasta local
            folder = "/app/uploads/whatsapp"
            os.makedirs(folder, exist_ok=True)

            file_path = os.path.join(folder, filename)

            # 🔥 baixar do WAHA
            headers = {"X-Api-Key": WAHA_API_KEY}
            response = requests.get(media_url, headers=headers, timeout=30)

            if response.status_code == 200:
                with open(file_path, "wb") as f:
                    f.write(response.content)

                content = f"https://trend.rspdataanalysis.com.br/uploads/whatsapp/{filename}"
                print("✅ ARQUIVO SALVO:", file_path)

            else:
                print("❌ ERRO DOWNLOAD:", response.status_code)
                content = body

        except Exception as e:
            print("❌ EXCEPTION DOWNLOAD:", e)
            content = "[erro_download_midia]"

    else:
        content = body

    print("📥 CONTEÚDO FINAL:", content)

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


       
        # 3️⃣ Salvar mensagem
        message = Message(
            conversation_id=conversation.id,
            content=content,
            sender="client",
            is_read=False,
            created_at=datetime.now(timezone.utc),

            # 👉 IDENTIFICAÇÃO
            message_type=message_type,

            # 👉 MÍDIA
            media_url=content if has_media else None,
            media_mimetype=mimetype,
            media_filename=media_filename,
            media_status=media_status,
            media_error=media_error   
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