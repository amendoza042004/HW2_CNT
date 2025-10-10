import React, { useState, useEffect } from "react";
import io from "socket.io-client";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faPaperPlane } from "@fortawesome/free-solid-svg-icons";
import "./App.css";

const socket = io("http://localhost:5001"); // match your Flask server port

function App() {
  const [displayName, setDisplayName] = useState("");
  const [message, setMessage] = useState("");
  const [chat, setChat] = useState([]);
  const [connected, setConnected] = useState(false);
  const [nameSet, setNameSet] = useState(false);
  const [nameError, setNameError] = useState("");

  useEffect(() => {
    socket.on("connect", () => {
      setConnected(true);
    });

    socket.on("disconnect", () => {
      setConnected(false);
    })

    socket.on("server_message", (msg) => {
      setChat((prev) => [...prev, { sender: "server", text: msg }]);
      if (typeof msg == "string" && msg.startsWith("Welcome ")){
        setNameSet(true);
        setNameError("");
      }
    });

    // Broadcast messages from others: "Alice says: ..."
    socket.on("chat_message", (msg) => {
      setChat((prev) => [...prev, { sender: "server", text: msg}])
    });

    //Joing/Leave announcements 
    socket.on("announce", (msg) => {
      setChat((prev) => [...prev, {sender: "server", text: msg}])
    });

    //Duplicate/Invalid handling 
    socket.on("name_error", (msg) => {
      setNameError(msg || "Name error");
      setNameSet(false);
    })

    return () => {
      socket.off("connect");
      socket.off("disconnect");
      socket.off("server_message");
      socket.off("chat_message");
      socket.off("announce");
      socket.off("name_error");
    };
  }, []);

  // Changed
  const handleSetName = () => {
    const trimmed = displayName.trim();
    if (!trimmed) {
      setNameError("Please enter a non-empty display name.");
      return;
    }
    setNameError("");
  
    const sendName = () => socket.emit("set_name", { display_name: trimmed });
  
    if (socket.connected) {
      // already connected: just send
      sendName();
    } else {
      // reconnect, then send once
      socket.once("connect", sendName);
      socket.connect();
    }
  };
  

  //Changed 
  const handleSend = () => {
    const trimmed = message.trim();
    if (!trimmed) return;
  
    // If user typed 'quit', perform a manual client disconnect
    if (trimmed.toLowerCase() === "quit") {
      setChat(prev => [...prev, { sender: "server", text: "You left the chat." }]);
      setMessage("");
      // Manual disconnect prevents auto-reconnect
      socket.disconnect();
      setConnected(false);
      setNameSet(false);   // return UI to the name screen
      return;
    }
  
    // Locally show what *you* sent (not an echo)
    setChat(prev => [...prev, { sender: "client", text: trimmed }]);
    socket.emit("chat_message", { message: trimmed });
    setMessage("");
  };
  

  return (
    <div className="app-container">
  <div className="chat-wrapper">
    <div className="navbar">
      <h1>TCP Chatroom</h1>
    </div>

    {!nameSet ? (
      <div className="name-setup">
        <h2>Enter your display name</h2>
        <input
          type="text"
          placeholder="Display name"
          value={displayName}
          onChange={(e) => setDisplayName(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSetName()}
        />
        <br />
        <button onClick={handleSetName}>Join Chat</button>
        {nameError && <p style={{color:"crimson", marginTop:8}}>{nameError}</p>}
      </div>
    ) : (
      <>
        <div className="chat-container">
          {chat.map((c, i) => (
            <div key={i} className={`message ${c.sender}`}>
              <div className="message-bubble">{c.text}</div>
            </div>
          ))}
        </div>

        <div className="input-bar">
          <input
            type="text"
            placeholder="Type your message..."
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
          />
          <button onClick={handleSend}>
            <FontAwesomeIcon icon={faPaperPlane} />
          </button>
        </div>
      </>
    )}
  </div>
</div>
  );
}

export default App;
