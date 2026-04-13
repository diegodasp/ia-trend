import { useEffect, useState, useRef } from "react"
import {
  DragDropContext,
  Droppable,
  Draggable
} from "@hello-pangea/dnd"

function App() {

  const [conversations, setConversations] = useState([])
  const [messages, setMessages] = useState([])
  const [stages, setStages] = useState([])
  const [qr, setQr] = useState(null)
  const [activeConversation, setActiveConversation] = useState(null)

  const loadQr = async () => {
  try {
    const res = await fetch(`${API}/connections/qr?company_id=1`)
    const data = await res.json()

    console.log("📡 QR DATA:", data)

    setWaStatus(data.status)

    if (data.qr && data.status === "SCAN_QR_CODE") {
      setQr(data.qr)
    }

  } catch (err) {
    console.error("Erro ao buscar QR:", err)
  }
}

  useEffect(() => {
  const interval = setInterval(() => {
    loadQr()
  }, 2000)

    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const formatTime = (dateString) => {
  if (!dateString) return ""

  const date = new Date(dateString)

    return date.toLocaleTimeString("pt-BR", {
      hour: "2-digit",
      minute: "2-digit"
    })
  }

  const [isEditingName, setIsEditingName] = useState(false);
  const [editedName, setEditedName] = useState("");

  const activeContact = conversations.find(
      c => c.id === activeConversation
    )

  const [unreadCounts, setUnreadCounts] = useState({});

  const formatDateLabel = (date) => {
      if (!date) return ""

      const d = new Date(date)
      const today = new Date()
      const yesterday = new Date()
      yesterday.setDate(today.getDate() - 1)

      if (d.toDateString() === today.toDateString()) {
        return "Hoje"
      }

      if (d.toDateString() === yesterday.toDateString()) {
        return "Ontem"
      }

      return d.toLocaleDateString("pt-BR")
    }  

  
  const groupedMessages = []

    let lastDate = null

    messages.forEach((m) => {
      const label = formatDateLabel(m.created_at)

      if (label !== lastDate) {
        groupedMessages.push({ type: "date", label })
        lastDate = label
      }

      groupedMessages.push({ type: "message", data: m })
    })

  const [quickReplies, setQuickReplies] = useState([])
  const [filteredReplies, setFilteredReplies] = useState([])
  const [showReplies, setShowReplies] = useState(false)

  const socketRef = useRef(null)

  const messagesEndRef = useRef(null)

  const scrollToBottom = () => {
  messagesEndRef.current?.scrollIntoView({ behavior: "auto" })
}
  
  const [waStatus, setWaStatus] = useState("loading")
  const STATUS_INTERVAL = 15000


  const API = "https://trend.rspdataanalysis.com.br/api"
  const COMPANY_ID = "1"

  // 🚀 DRAG FUNCTION
  const onDragEnd = async (result) => {
    const { destination, source, draggableId } = result

    if (!destination) return

    if (destination.droppableId === source.droppableId) return

    const conversationId = draggableId
    const newStageId = destination.droppableId

    
    try {
      await fetch(
        `${API}/conversations/${conversationId}/move-stage?stage_id=${newStageId}`,
        {
          method: "PATCH",
          headers: { "x-company-id": COMPANY_ID }
        }
      )

      // Atualização local (UX instantânea)
      setConversations(prev =>
        prev.map(conv =>
          conv.id == conversationId
            ? { ...conv, stage_id: parseInt(newStageId) }
            : conv
        )
      )

    } catch (err) {
      console.error("Erro ao mover:", err)
    }
  }

  // 🔥 WEBSOCKET
  useEffect(() => {

    const socket = new WebSocket("wss://trend.rspdataanalysis.com.br/ws/chat")
    socketRef.current = socket

    socket.onopen = () => {
      console.log("WebSocket conectado")
      socket.send("ping")
    }

    socket.onmessage = (event) => {
      const data = JSON.parse(event.data)

      if (data.type === "new_message") {
          loadInbox()

          if (activeConversation === data.conversation_id || activeConversation === data.conversationId) {
            setMessages((prev) => [...prev, data])
          }
        }
    }

    const interval = setInterval(() => {
      if (socket.readyState === WebSocket.OPEN) {
        socket.send("ping")
      }
    }, 30000)

    return () => {
      clearInterval(interval)
      socket.close()
    }

  }, [])

  useEffect(() => {
    loadInbox()
    loadStages()
    loadQuickReplies()
    loadStatus()
    loadUnreadCounts()
  }, [])

  async function loadInbox() {
    const res = await fetch(`${API}/inbox`, {
      headers: { "x-company-id": COMPANY_ID }
    })
    const data = await res.json()
    setConversations(data || [])
  }

 async function loadStages() {
  try {
    console.log("===> loadStages DISPAROU")
      const res = await fetch(`${API}/kanban-stages?company_id=${COMPANY_ID}`)
     
    console.log("Status:", res.status)

    const data = await res.json()

    console.log("RETORNO DA API:", data)
    console.log("É array?", Array.isArray(data))
    console.log("Primeiro item:", data?.[0])

    setStages(Array.isArray(data) ? data : [])

  } catch (err) {
    console.error("ERRO loadStages:", err)
  }
 }
 async function loadQuickReplies() {
  try {
    console.log("===> loadQuickReplies")

    const res = await fetch(`${API}/quick-replies`, {
      headers: { "x-company-id": COMPANY_ID }
    })

    console.log("Status quick replies:", res.status)

    const data = await res.json()

    console.log("Quick replies:", data)

    setQuickReplies(data || [])

  } catch (err) {
    console.error("Erro quick replies:", err)
  }
 }



const loadUnreadCounts = async () => {
  try {
    const res = await fetch(
      "https://trend.rspdataanalysis.com.br/api/unread-count?company_id=1"
    );

    console.log("STATUS:", res.status);

    const data = await res.json();

    console.log("UNREAD RAW:", data);
    console.log("TIPO:", typeof data);
    console.log("É ARRAY?", Array.isArray(data));

    const map = {};
   data.forEach((item) => {
      const convId = item.conversation_id || item.id;
      map[convId] = item.unread_count ?? item.unread ?? 0;
    });

    console.log("UNREAD MAP:", map); // 👈 IMPORTANTE

    setUnreadCounts(map);
  } catch (err) {
    console.error("Erro unread:", err);
  }
};

 
 async function loadStatus() {
  try {
    const res = await fetch(`${API}/connections/status`)
    const data = await res.json()
    setWaStatus(data.status)
  } catch (err) {
    console.error("Erro status:", err)
    setWaStatus("ERROR")
  }
 }


  async function openConversation(id) {
    setActiveConversation(id)

    await fetch(`${API}/conversations/${id}/mark-read`, {
      method: "PATCH",
      headers: { "x-company-id": COMPANY_ID }
    })

    const res = await fetch(`${API}/conversations/${id}/messages`, {
      headers: { "x-company-id": COMPANY_ID }
    })

    const data = await res.json()
    
    setMessages(data || [])

    setTimeout(() => {
      scrollToBottom()
    }, 100)

    loadInbox()
    loadUnreadCounts()
  }

  async function sendMessage(e) {
    e.preventDefault()

    const content = e.target.message.value.trim()
    if (!content) return

    await fetch(`${API}/send-message`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-company-id": COMPANY_ID
      },
      body: JSON.stringify({
        content,
        sender: "agent",
        conversation_id: activeConversation || null
      })
    })

    e.target.reset()
    openConversation(activeConversation)
  }

  async function moveStage(conversationId, stageId) {
    await fetch(
      `${API}/conversations/${conversationId}/move-stage?stage_id=${stageId}`,
      {
        method: "PATCH",
        headers: { "x-company-id": COMPANY_ID }
      }
    )
    await loadInbox()
  }

  function conversationsByStage(stageId) {
    return conversations.filter(
      (c) => Number(c.stage_id || 1) === Number(stageId)
    )
  }

  function handleTyping(text) {
    if (text.startsWith("/")) {
      const search = text.replace("/", "").toLowerCase()
      const filtered = quickReplies.filter(q =>
        q.shortcut.toLowerCase().includes(search)
      )
      setFilteredReplies(filtered)
      setShowReplies(true)
    } else {
      setShowReplies(false)
    }
  }

 
  function formatContact(name) {
    if (!name) return "Sem nome"

    const clean = name
      .replace("@c.us", "")
      .replace("@lid", "")

    // formata tipo (31) 97728-0000
    if (clean.length === 13) {
      return `(${clean.slice(2,4)}) ${clean.slice(4,9)}-${clean.slice(9)}`
    }

    return clean
  }


  function selectReply(reply) {
    const input = document.querySelector("input[name='message']")
    input.value = reply.message
    setShowReplies(false)
  }

  const stageColors = {
  1: "border-l-4 border-blue-500",
  2: "border-l-4 border-yellow-500",
  3: "border-l-4 border-orange-500",
  4: "border-l-4 border-green-500",
}

  return (
  <div className="flex h-screen bg-gray-100 overflow-hidden">

    {/* KANBAN (ESQUERDA) */}
    <div className="w-[60%] border-r bg-white overflow-auto h-full">

      {/* HEADER */}
      <div className="p-4 font-bold text-lg border-b flex items-center justify-between">

        <div className="flex items-center gap-3">
          <img src="/logo.png" className="w-8 h-8 object-contain" />
          <span>IA Trend • Atendimento Inteligente</span>
        </div>

        <span className={`text-sm font-semibold ${
          waStatus === "CONNECTED" ? "text-green-600" : "text-red-600"
        }`}>
          {waStatus === "CONNECTED" ? "🟢 Conectado" : "🔴 Desconectado"}
        </span>

        {waStatus !== "WORKING" && (
          <button
            onClick={async () => {
              console.log("🔥 BOTÃO CLICADO")

              if (waStatus === "DISCONNECTED" || waStatus === "STOPPED") {
                await fetch(`${API}/connections/start?company_id=1`, {
                  method: "POST",
                  headers: { "x-company-id": COMPANY_ID }
                })
              }

              loadQr()
            }}
            className="bg-green-600 text-white px-3 py-1 rounded text-sm"
          >
            Conectar
          </button>
        )}
      </div>

      {/* QR */}
      <div className="p-4">
        <p className="text-xs text-gray-500 mb-2">
          Status: {waStatus}
        </p>

        {qr && (
          <div className="flex justify-center items-center h-[400px]">
            <img
              src={qr}
              alt="QR"
              className="w-90 h-90 mx-auto"
            />
          </div>
        )}

        {waStatus === "WORKING" && (
          <div className="text-green-600 font-bold text-center mt-2">
            ✅ WhatsApp conectado
          </div>
        )}
      </div>

      {/* KANBAN BOARD */}
      <DragDropContext onDragEnd={onDragEnd}>
        <div className="flex gap-4 p-4 overflow-x-auto overflow-y-hidden w-full h-[calc(100vh-120px)]">

          {stages.map(stage => (
            <Droppable droppableId={stage.id.toString()} key={stage.id}>
              {(provided) => (
                <div
                  ref={provided.innerRef}
                  {...provided.droppableProps}
                  className="w-80 min-w-[200px] max-w-[200px] bg-gray-100 rounded p-2 flex flex-col max-h-full"
                >
                  <div className="font-bold mb-2">
                    {stage.name}
                  </div>

                  <div className="overflow-y-auto flex-1">

                  {conversationsByStage(stage.id).map((conv, index) => (
                    <Draggable
                      key={conv.id}
                      draggableId={conv.id.toString()}
                      index={index}
                    >
                      
                      {(provided, snapshot) => (
                        <div
                          ref={provided.innerRef}
                          {...provided.draggableProps}
                          {...provided.dragHandleProps}
                          className={`p-2 mb-2 rounded shadow cursor-pointer border-l-4 ${
                            snapshot.isDragging
                              ? "bg-blue-100 scale-105 border-blue-400"
                              : conv.unread_count > 0
                                ? "bg-green-50 hover:bg-green-100 border-green-500"
                                : "bg-white hover:bg-gray-50 border-transparent"
                          } ${stageColors[conv.stage_id] || ""}`}
                          onClick={() => openConversation(conv.id)}
                        >
                          <div className="font-semibold">
                            {formatContact(conv.name || "Novo Cliente")}
                          </div>

                          <div className="text-xs text-gray-500 break-words whitespace-pre-wrap">
                            {conv.last_message?.message_type === "image" && "🖼️ Imagem"}
                            {conv.last_message?.message_type === "audio" && "🎧 Áudio"}
                            {conv.last_message?.message_type === "video" && "🎥 Vídeo"}
                            {conv.last_message?.message_type === "document" && "📄 Documento"}
                            {(!conv.last_message?.message_type || conv.last_message?.message_type === "text") &&
                              conv.last_message?.content}
                          </div>

                          <div className="text-xs font-semibold mt-1 text-gray-600">
                            {stages.find(s => s.id === conv.stage_id)?.name}
                          </div>

                          {conv.unread_count > 0 && (
                            <div className="mt-2 flex justify-end">
                              <div className="bg-green-500 text-white text-xs min-w-[20px] h-5 px-1 flex items-center justify-center rounded-full">
                                {conv.unread_count}
                              </div>
                            </div>
                          )}

                        </div>
                      )}
                    </Draggable>
                  ))}</div>

                  {provided.placeholder}
                </div>
              )}
            </Droppable>
          ))}

        </div>
      </DragDropContext>

    </div>

    {/* CHAT (DIREITA) */}
    <div className="flex-1 flex flex-col h-full">

      <div className="p-4 border-b font-bold bg-white flex items-center gap-2">

        {activeConversation && activeContact ? (

          isEditingName ? (
            <>
              <input
                className="border px-2 py-1 rounded text-sm"
                value={editedName}
                onChange={(e) => setEditedName(e.target.value)}
              />

              <button
                className="text-green-600 text-sm"
                onClick={async () => {
                  try {
                    await fetch(`/api/contacts/${activeContact.contact_id}`, {
                      method: "PUT",
                      headers: { "Content-Type": "application/json" },
                      body: JSON.stringify({ name: editedName }),
                    })

                    activeContact.contact_name = editedName
                    setIsEditingName(false)

                  } catch (err) {
                    console.error("Erro ao atualizar nome", err)
                  }
                }}
              >
                Salvar
              </button>
            </>
          ) : (
            <>
              <span
                onClick={() => {
                  setEditedName(activeContact.contact_name || "")
                  setIsEditingName(true)
                }}
                className="cursor-pointer"
              >
                {formatContact(activeContact?.contact_name || "")}
              </span>

              <button
                className="text-gray-400 text-xs"
                onClick={() => {
                  setEditedName(activeContact.contact_name || "")
                  setIsEditingName(true)
                }}
              >
                ✏️
              </button>
            </>
          )

        ) : (
          "Selecione uma conversa"
        )}

      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-3 h-0">
        {groupedMessages.map((item, index) => {
        
          if (item.type === "date") {
            return (
              <div
                key={`date-${index}`}
                className="text-center text-xs text-gray-500 my-2"
              >
                {item.label}
              </div>
            )
          }

          const m = item.data

          return (
            <div
              key={m.id}
              className={`max-w-xs p-3 rounded ${
                m.sender === "agent"
                  ? "bg-green-200 ml-auto"
                  : "bg-white border"
              }`}
            >
              {console.log("MESSAGE:", m)}
              <div className="flex flex-col">

                {m.message_type === "image" && (
                  <img
                    src={m.content}
                    alt="media"
                    className="max-w-[200px] rounded mt-1 cursor-pointer"
                    onClick={() => window.open(m.content, "_blank")}
                  />
                )}

                {m.message_type === "audio" && (
                  <audio controls className="mt-1">
                    <source src={m.content} type={m.media_mimetype || "audio/ogg"} />
                    Seu navegador não suporta áudio
                  </audio>
                )}

                {m.message_type === "document" && (
                  <a
                    href={m.content}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-600 underline mt-1"
                  >
                    📄 Abrir documento
                  </a>
                )}

                {(!m.message_type || m.message_type === "text") && (
                  <span className="whitespace-pre-wrap break-words">
                    {m.content}
                  </span>
                )}

                <span className="text-xs text-gray-500 mt-1 text-right">
                  {formatTime(m.created_at)}
                </span>

                {m.sender === "agent" && (
                  <span className="text-[10px] text-gray-400 text-right">
                    {m.is_read ? "✔✔" : "✔"}
                  </span>
                )}
              </div>
            </div>
          )
        })}

        {/* 🔥 ESSA LINHA É A CHAVE */}
        <div ref={messagesEndRef} />
      </div>

      {activeConversation && (
        <div className="p-4 border-t bg-white">
          <form onSubmit={sendMessage} className="flex gap-2">
            <input
              name="message"
              className="flex-1 border rounded p-2"
            />
            <button className="bg-green-500 text-white px-4 rounded">
              Enviar
            </button>
          </form>
        </div>
      )}

    </div>

  </div>
)
}

export default App