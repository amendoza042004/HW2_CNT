// src/Admin.jsx
import React, { useEffect, useState } from "react";
import io from "socket.io-client";

const socket = io("http://localhost:5001", { query: { role: "admin" } });

export default function Admin() {
  const [log, setLog] = useState([]);
  const [users, setUsers] = useState([]);
  const [status, setStatus] = useState("Connecting…");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    const add = (text, cls="") => setLog((prev) => [...prev, { text, cls }]);

    socket.on("connect",    () => { setStatus("Connected"); add("[monitor connected]", "sys"); });
    socket.on("disconnect", () => { setStatus("Disconnected"); add("[monitor disconnected]", "sys"); });
    socket.on("announce",   m  => add(m, /joined/.test(m) ? "join" : "leave"));
    socket.on("server_message", m => add(m, "sys"));
    socket.on("chat_message",   m => add(m, "msg"));
    socket.on("name_error",     m => add("[name_error] " + m, "sys"));
    socket.on("user_list",      names => setUsers(names || []));
    socket.on("server_log", (line) => {
        let cls = "sys";
        if (/has left the chatroom\./i.test(line)) cls = "leave";
        else if (/has joined the chat\./i.test(line)) cls = "join";
        else if (/^\s*[^:[\]]+\s*:\s/.test(line)) cls = "msg";
        add(line, cls);
      });
    return () => {
      socket.off("connect"); socket.off("disconnect");
      socket.off("announce"); socket.off("server_message");
      socket.off("chat_message"); socket.off("name_error");
      socket.off("user_list");
+     socket.off("server_log"); // <--- NEW
    };
  }, []);


  const sendAnnouncement = (e) => {
    e.preventDefault();
    const text = msg.trim();
    if (!text) return;
    socket.emit("admin_broadcast", { message: text });
    setLog((prev) => [...prev, { text: "[sent] Server: " + text, cls: "sys" }]);
    setMsg("");
  };

  return (
    <div style={{display:"grid", gridTemplateColumns:"280px 1fr", height:"100vh", fontFamily:"system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif"}}>
      <aside style={{borderRight:"1px solid #ddd", padding:12, overflow:"auto"}}>
        <h3>Connected Users</h3>
        <ul style={{listStyle:"none", padding:0, marginTop:8}}>
          {users.map(u => <li key={u} style={{padding:"6px 4px", borderBottom:"1px dashed #e5e7eb"}}>{u}</li>)}
        </ul>
      </aside>
      <main style={{display:"grid", gridTemplateRows:"auto 1fr auto"}}>
        <header style={{padding:"12px 16px", borderBottom:"1px solid #ddd", display:"flex", justifyContent:"space-between"}}>
          <h1 style={{margin:0, fontSize:18}}>Chat Admin Monitor</h1>
          <div style={{fontSize:12, opacity:.8}}>{status}</div>
        </header>
        <div id="log" style={{padding:16, overflow:"auto", whiteSpace:"pre-wrap"}}>
          {log.map((l,i) => (
            <div key={i} style={{
              margin:"0 0 6px",
              color: l.cls==="join" ? "#16a34a" : l.cls==="leave" ? "#ef4444" : l.cls==="msg" ? "#0ea5e9" : "inherit"
            }}>{l.text}</div>
          ))}
        </div>
        <form onSubmit={sendAnnouncement} style={{display:"flex", gap:8, padding:"10px 12px", borderTop:"1px solid #ddd"}}>
          <input
            type="text"
            placeholder="Type a server announcement…"
            value={msg}
            onChange={(e)=>setMsg(e.target.value)}
            style={{flex:1, padding:"8px 10px", border:"1px solid #ccc", borderRadius:8}}
          />
          <button type="submit" style={{padding:"8px 12px", border:"1px solid #bbb", borderRadius:8, background:"#f3f4f6", cursor:"pointer"}}>Send</button>
        </form>
      </main>
    </div>
  );
}
