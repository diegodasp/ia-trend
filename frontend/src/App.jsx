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
  const [activeConversation, setActiveConversation] = useState(null)

  const [quickReplies, setQuickReplies] = useState([])
  const [filteredReplies, setFilteredReplies] = useState([])
  const [showReplies, setShowReplies] = useState(false)

  const socketRef = useRef(null)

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
          conv.conversation_id == conversationId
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

        if (activeConversation === data.conversation_id) {
          openConversation(data.conversation_id)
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

    const res = await fetch(`https://trend.rspdataanalysis.com.br/api/quick-replies`, {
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

    loadInbox()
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
        conversation_id: activeConversation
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

    <div className="flex h-screen bg-gray-100">

      {/* kanban */}
      <div className="w-1/2 border-r bg-white overflow-x-auto">

        <div className="p-4 font-bold text-lg border-b">
          IA Trend • Atendimento Inteligente
        </div>

        <DragDropContext onDragEnd={onDragEnd}>
          <div className="flex gap-4 p-4">

            {stages.map(stage => (

              <Droppable droppableId={stage.id.toString()} key={stage.id}>
                {(provided) => (
                  <div
                    ref={provided.innerRef}
                    {...provided.droppableProps}
                    className="w-64 bg-gray-100 rounded p-2"
                  >

                    <div className="font-bold mb-2">
                      {stage.name}
                    </div>

                    {conversationsByStage(stage.id).map((conv, index) => (

                      <Draggable
                        key={conv.conversation_id}
                        draggableId={conv.conversation_id.toString()}
                        index={index}
                      >
                        {(provided, snapshot) => (
                          <div
                            ref={provided.innerRef}
                            {...provided.draggableProps}
                            {...provided.dragHandleProps}
                            className={`p-2 mb-2 rounded shadow cursor-pointer transition-all duration-200 ${
                              snapshot.isDragging
                                ? "bg-blue-100 scale-105"
                                : "bg-white hover:bg-gray-50"
                            } ${stageColors[conv.stage_id] || ""}`}
                            onClick={() => openConversation(conv.conversation_id)}
                          >

                            <div className="font-semibold">
                              {conv.contact_name}
                            </div>

                            <div className="text-xs text-gray-500">
                              {conv.last_message}
                            </div>
                            <div className="text-xs font-semibold mt-1 text-gray-600">
                              {stages.find(s => s.id === conv.stage_id)?.name}
                            </div>
                           
                          </div>
                        )}
                      </Draggable>

                    ))}

                    {provided.placeholder}

                  </div>
                )}
              </Droppable>

            ))}

          </div>
        </DragDropContext>

      </div>

      {/* CHAT */}
      <div className="flex-1 flex flex-col">

        <div className="p-4 border-b font-bold bg-white">
          {activeConversation
            ? `Chat da conversa #${activeConversation}`
            : "Selecione uma conversa"}
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-3">

          {messages.map((m) => (
            <div
              key={m.id}
              className={`max-w-xs p-3 rounded ${
                m.sender === "agent"
                  ? "bg-green-200 ml-auto"
                  : "bg-white border"
              }`}
            >
              {m.content}
            </div>
          ))}

        </div>

        {activeConversation && (

          <div className="p-4 border-t bg-white">

            {showReplies && (
              <div className="border rounded mb-2 bg-white shadow">
                {filteredReplies.map(r => (
                  <div
                    key={r.id}
                    className="p-2 cursor-pointer hover:bg-gray-100"
                    onClick={() => selectReply(r)}
                  >
                    /{r.shortcut}
                  </div>
                ))}
              </div>
            )}

            <form onSubmit={sendMessage} className="flex gap-2">

              <input
                name="message"
                placeholder="Digite uma mensagem..."
                className="flex-1 border rounded p-2"
                onChange={(e) => handleTyping(e.target.value)}
              />

              <button
                type="submit"
                className="bg-green-500 text-white px-4 rounded"
              >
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
