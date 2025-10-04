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

  useEffect(() => {
    socket.on("connect", () => {
      setConnected(true);
    });

    socket.on("server_message", (msg) => {
      setChat((prev) => [...prev, { sender: "server", text: msg }]);
    });

    return () => {
      socket.off("server_message");
    };
  }, []);

  const handleSetName = () => {
    if (!displayName) return;
    socket.emit("set_name", { display_name: displayName });
    setNameSet(true);
  };

  const handleSend = () => {
    if (!message) return;
    socket.emit("chat_message", { message });
    // Add client message locally
    setChat((prev) => [...prev, { sender: "client", text: message }]);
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
        />
        <br />
        <button onClick={handleSetName}>Join Chat</button>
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
