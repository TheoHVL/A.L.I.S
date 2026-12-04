import { useState, useEffect, type SubmitEvent} from 'react'

type Message = {
  role: "user" | "assistant";
  content: string;
}

function App() {
  const [statut, setStatut] = useState('Chargement...')
  const [messages, setMessages] = useState<Message[]>([])
  const [draft, setDraft] = useState("")

  useEffect(() => {
    fetch('/api/health')
      .then((r) => r.json())
      .then((d) => setStatut(d.status))
      .catch(() => setStatut('serveur injoignable'))
  }, [])

  const messageItems = messages.map((message,index) => (
    <div key={index}>
        <strong>{message.role === "user" ? "Toi" : "ALIS"} : </strong>
        <span>{message.content}</span>
    </div>
  ))

  async function handleSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault()
    const trimmedMessage = draft.trim()
    if (trimmedMessage === "") {
      return
    }

    const userMessage: Message = { role: "user", content: trimmedMessage }
    
    setMessages((prev) => [...prev, userMessage])
    setDraft("")

    try {
      const response = await fetch('/api/chat', {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: trimmedMessage }), 
      })

      if (!response.ok) {
        let message = "Le serveur est injoignable"     // valeur par défaut
        try {
          const corps = await response.json()   // Peut échouer si le backend est éteind
          if (typeof corps.detail === "string") {
            message = corps.detail                         // on remplace par le vrai texte
          }
        } catch {
          // JSON illisible (backend éteint) : on garde le texte de secours
        }
        throw new Error(message)
      }

      const assistantMessage: Message = await response.json()
      setMessages((prev) => [...prev, assistantMessage])
      
    } catch (error) {
      let message = "Serveur injoignable"
      if (error instanceof Error){
        console.error("Erreur lors de l'envoi :", error.message)
        message = error.message
      } 
      setMessages((prev) => [
        ...prev, 
        { role: "assistant", content: message }
      ])
    }
  }

  return (
    <>
    <h1>ALIS</h1>
    <p>État de l'API : {statut}</p>
    <div>{messageItems}</div>


  <form onSubmit={handleSubmit}>
    <input value={draft} onChange={(e) => setDraft(e.target.value)} />
    <button type="submit">Envoyer</button>
  </form>
    </>
  )
}
export default App
