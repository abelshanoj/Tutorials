import { useEffect, useState } from "react";
import { sendMsg, connect } from "./api"
import "./App.css"

function App() {
  useEffect(() => {
    connect()
  }, [])

  const send = () => {
    console.log("Hello")
    sendMsg("Hello")
  }

  const [message, setMessage] = useState("")

  return (
    <div className="App">
      <form onSubmit={send}>
        <input
          placeholder="Type something..."
          type="text"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
        />
        <button type="submit">Hit</button>
      </form>
    </div>
  );
}

export default App
