from fastapi import WebSocket, WebSocketDisconnect

# 🔌 Lista de conexões ativas
connections: list[WebSocket] = []


# 🔗 Conectar cliente
async def connect(websocket: WebSocket):
    await websocket.accept()
    connections.append(websocket)

    print("🟢 Cliente conectado")
    print("🔢 Total de conexões:", len(connections))


# ❌ Desconectar cliente
def disconnect(websocket: WebSocket):
    if websocket in connections:
        connections.remove(websocket)

    print("🔴 Cliente desconectado")
    print("🔢 Total de conexões:", len(connections))


# 📡 Enviar mensagem para todos
async def broadcast(message: dict):
    print("📡 Broadcast disparado")
    print("👥 Conexões ativas:", len(connections))
    print("📨 Mensagem:", message)

    disconnected = []

    for connection in connections:
        try:
            await connection.send_json(message)
        except Exception as e:
            print("⚠️ Erro ao enviar:", e)
            disconnected.append(connection)

    # 🧹 limpa conexões mortas
    for connection in disconnected:
        disconnect(connection)