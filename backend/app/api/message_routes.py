from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import asc
import asyncio
import requests

from app.database.database import SessionLocal
from app.models.message import Message
from app.models.contact import Contact
from app.models.conversation import Conversation
from app.models.connection import Connection  # 🔥 NOVO
from app.schemas.message_schema import MessageCreate
from app.services.message_service import create_message
from app.websocket.chat_socket import broadcast
from datetime import datetime, timezone

router = APIRouter()


# 🔌 Conexão com banco
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/send-message")
async def send_message(message: MessageCreate, db: Session = Depends(get_db)):

    # 🔍 Busca a conversa
    conversation = db.query(Conversation).filter(
        Conversation.id == message.conversation_id
    ).first()

    if not conversation:
        return {"error": "Conversa não encontrada"}

    # 🔍 Busca o contato
    contact = db.query(Contact).filter(
        Contact.id == conversation.contact_id
    ).first()

    if not contact:
        return {"error": "Contato não encontrado"}

    # 🔥 BUSCA A CONEXÃO DA EMPRESA
    connection = db.query(Connection).filter(
        Connection.company_id == conversation.company_id
    ).first()

    if not connection:
        return {"error": "Conexão não encontrada para essa empresa"}

    # 📤 ENVIA PARA O WAHA
    chat_id = contact.phone

    # 🔥 se já tiver sufixo, usa direto
    if "@" in chat_id:
        pass
    else:
        # fallback padrão antigo
        chat_id = f"{chat_id}@c.us"

    try:
        response = requests.post(
            "http://waha:3000/api/sendText",
            headers={
                "X-Api-Key": "super123"
            },
            json={
                "session": connection.session_name,  # 🔥 MULTI SESSÃO
                "chatId": chat_id,
                "text": message.content
            }
        )

        print("🚀 SEND_MESSAGE FOI CHAMADO")
        print("📤 Session:", connection.session_name)
        print("📤 Enviado para WAHA:", response.status_code, response.text)

    except Exception as e:
        print("❌ Erro ao enviar para WAHA:", e)

    # 💾 SALVA NO BANCO
    new_message = create_message(
        db,
        message.content,
        message.sender,
        message.conversation_id
    )

    # 🔥 WEBSOCKET
    await broadcast({
        "type": "new_message",
        "conversation_id": conversation.id,
        "id": new_message.id,
        "content": new_message.content,
        "sender": new_message.sender,
        "created_at": new_message.created_at.isoformat() if new_message.created_at else None
    })

    return new_message


# 📄 Listar todas mensagens (debug)
@router.get("/messages")
def list_messages(db: Session = Depends(get_db)):
    return db.query(Message).all()


# 💬 Mensagens de uma conversa
@router.get("/conversations/{conversation_id}/messages")
def get_conversation_messages(conversation_id: int, db: Session = Depends(get_db)):
    
    # 🔥 MARCAR COMO LIDA (mensagens do agent)
    db.query(Message).filter(
        Message.conversation_id == conversation_id,
        Message.sender == "client",
        Message.is_read == False
    ).update({
        Message.is_read: True
    })

    db.commit()

    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(
        Message.created_at.is_(None),
        Message.created_at.asc(),
        Message.id.asc()
    ).all()

    return messages


# 📥 Receber mensagem externa (WhatsApp/API/etc)
@router.post("/receive-message")
async def receive_message(
    phone: str,
    content: str,
    company_id: int,
    db: Session = Depends(get_db)
):

    # 🔍 Busca ou cria contato
    contact = db.query(Contact).filter(Contact.phone == phone).first()

    if not contact:
        contact = Contact(
            name=phone,
            phone=phone,
            company_id=company_id
        )
        db.add(contact)
        db.commit()
        db.refresh(contact)

    # 🔍 Busca ou cria conversa
    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.contact_id == contact.id,
            Conversation.company_id == company_id
        )
        .first()
    )

    if not conversation:
        conversation = Conversation(
            contact_id=contact.id,
            company_id=company_id,
            stage_id=1
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    # 💬 Cria mensagem
    from_me = payload.get("fromMe")

    if from_me:
        sender = "agent"
        is_read = True
    else:
        sender = "client"
        is_read = False

    message = Message(
        content=content,
        sender=sender,
        is_read=is_read,
        conversation_id=conversation.id,
        created_at=datetime.now(timezone.utc)
    )

    db.add(message)
    db.commit()
    db.refresh(message)

    # 🔥 DISPARA WEBSOCKET
    asyncio.create_task(
        broadcast({
            "type": "new_message",
            "conversation_id": conversation.id,
            "id": message.id,
            "content": message.content,
            "sender": message.sender,
            "created_at": message.created_at.isoformat() if message.created_at else None
        })
    )

    return message


# 👁️ Marcar como lida (versão 1)
@router.post("/conversations/{conversation_id}/mark-as-read")
def mark_conversation_as_read(conversation_id: int, db: Session = Depends(get_db)):

    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id,
        Message.sender == "client",
        Message.is_read == False
    ).all()

    for message in messages:
        message.is_read = True

    db.commit()

    return {
        "conversation_id": conversation_id,
        "marked_as_read": len(messages)
    }


# 👁️ Marcar como lida (versão 2)
@router.patch("/conversations/{conversation_id}/mark-read")
def mark_messages_as_read(conversation_id: int, db: Session = Depends(get_db)):

    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id,
        Message.sender == "client",
        Message.is_read == False
    ).all()

    for m in messages:
        m.is_read = True

    db.commit()

    return {"status": "messages marked as read"}