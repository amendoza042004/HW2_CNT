from flask import Flask, request
from flask import render_template_string 
from flask_socketio import SocketIO, emit, disconnect, join_room
import sys, io
import signal
import logging

# --- Disable Flask logs ---
logging.getLogger('werkzeug').disabled = True

# --- Flask & SocketIO setup ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins="*")
app.logger.disabled = True

# Mirror all console output to admins for server GUI 
class _SocketIOTee(io.TextIOBase):
    def __init__(self, orig, emitter):
        self._orig = orig
        self._buf = ""
        self._emit = emitter

    def write(self, s):
        # write to real console
        self._orig.write(s)
        # buffer and emit complete lines
        self._buf += s
        while "\n" in self._buf:
            line, self._buf = self._buf.split("\n", 1)
            if line:
                try:
                    self._emit(line)
                except Exception:
                    pass
        return len(s)

    def flush(self):
        self._orig.flush()

def _emit_to_admins(line: str):
    socketio.emit("server_log", line, room="admins")

sys.stdout = _SocketIOTee(sys.stdout, _emit_to_admins)
sys.stderr = _SocketIOTee(sys.stderr, _emit_to_admins)


clients = {}

#Added this: Helper to get current (non-empty) display names (for duplicate checks)
def current_names():
    return {info.get("name") for info in clients.values() if info.get("name")}

def emit_user_list():
    names = sorted([
        info.get("name")
        for info in clients.values()
        if info.get("name") and not info.get("admin", False)
    ])
    socketio.emit("user_list", names) 

# --- Socket.IO events ---

@socketio.on('connect')
def handle_connect():
    session_id = request.sid
    ref = request.headers.get('Referer', '') or ''
    is_admin = ('/admin' in ref) or (request.args.get('role') == 'admin')

    clients[session_id] = {"name": None, "admin": is_admin}

    if is_admin:
        join_room("admins")
    else:
        join_room("users")  

    print(f"Client connected (awaiting name) from {request.remote_addr} "
          f"{'(admin)' if is_admin else ''}")


@socketio.on('disconnect')
def handle_disconnect():
    sid = request.sid
    info = clients.pop(sid, None)
    if not info:
        return
    name = info.get("name")
    is_admin = info.get("admin", False)

    if not name:
        return  

    print(f"{name} has left the chatroom.{ ' (admin)' if is_admin else '' }")  # mirrored to Admin

    if not is_admin:
        emit("announce", f"{name} has left the chatroom.", room="users")  # <--- was broadcast

    emit_user_list()

@socketio.on('set_name')
def handle_set_name(data):
    session_id = request.sid
    name = (data or {}).get("display_name", "").strip()

    if not name:
        emit("name_error", "Please enter a non-empty display name.")
        return

    if name in current_names():
        print(f"[set_name] rejected duplicate: {name}")
        emit("name_error", f"'{name}' is taken. Please choose another name.")
        return

    clients[session_id]['name'] = name
    is_admin = clients[session_id].get("admin")
    print(f"Client {name} connected from ({request.remote_addr}, {request.environ.get('REMOTE_PORT')})"
          f"{' (admin)' if is_admin else ''}")

    emit("server_message", f"Welcome {name}! You may start chatting.", to=session_id)

    if not is_admin:
        emit("announce", f"{name} has joined the chat.", broadcast=True, include_self=False)

    emit_user_list()  # [ADDED]

@socketio.on('chat_message')
def handle_chat_message(data):
    session_id = request.sid
    name = clients.get(session_id, {}).get('name') or "Anonymous"
    message = (data or {}).get('message', '').strip()
    if not message:
        return

    if message.lower() == "quit":
        disconnect(session_id)
        return

    print(f"{name}: {message}")  
    emit("chat_message", f"{name} says: {message}", room="users", include_self=False)  # <--- only users

#Allow /admin to send an announcement to all clients
@socketio.on("admin_broadcast")
def handle_admin_broadcast(data):
    msg = (data or {}).get("message", "").strip()
    if not msg:
        return
    emit("chat_message", f"Server: {msg}", broadcast=True, include_self=False)


# --- Graceful shutdown ---
def shutdown_handler(sig, frame):
    print("\nServer shutting down. Disconnecting clients...")
    for session_id in list(clients.keys()):
        disconnect(session_id)
    socketio.stop()

signal.signal(signal.SIGINT, shutdown_handler)
signal.signal(signal.SIGTERM, shutdown_handler)

# --- HTTP route (optional) ---
@app.route("/")
def index():
    return "SocketIO server running."

@app.route("/admin")
def admin():
    return render_template_string("""<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>Chat Admin Monitor</title>
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <style>
      :root { color-scheme: light dark; }
      body { margin:0; font-family: system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif; display:grid; grid-template-rows:auto 1fr auto; height:100vh; }
      header { padding:12px 16px; border-bottom:1px solid #ddd; display:flex; justify-content:space-between; }
      #log { padding:16px; overflow:auto; white-space:pre-wrap; }
      form { display:flex; gap:8px; padding:12px 16px; border-top:1px solid #ddd; }
      input[type=text]{ flex:1; padding:8px 10px; border:1px solid #ccc; border-radius:8px; }
      button { padding:8px 12px; border:1px solid #bbb; border-radius:8px; background:#f3f4f6; cursor:pointer; }
      .line{ margin:0 0 6px; } .join{ color:#16a34a; } .leave{ color:#ef4444; } .msg{ color:#0ea5e9; } .sys{ opacity:.8; }
    </style>
  </head>
  <body>
    <header>
      <h1>Chat Admin Monitor</h1>
      <div id="status">Connecting…</div>
    </header>

    <div id="log"></div>

    <form id="announce">
      <input id="announcement" type="text" placeholder="Type a server announcement…" />
      <button type="submit">Send</button>
    </form>

    <script src="https://cdn.socket.io/4.7.5/socket.io.min.js"></script>
    <script>
      const logEl = document.getElementById("log");
      const status = document.getElementById("status");
      const form = document.getElementById("announce");
      const input = document.getElementById("announcement");

      const log = (text, cls="line") => {
        const el = document.createElement("div");
        el.className = cls;
        el.textContent = text;
        logEl.appendChild(el);
        el.scrollIntoView({ behavior: "instant", block: "end" });
      };

      const socket = io(); // same origin

      socket.on("connect", () => { status.textContent = "Connected"; log("[monitor connected]", "line sys"); });
      socket.on("disconnect", () => { status.textContent = "Disconnected"; log("[monitor disconnected]", "line sys"); });

      socket.on("announce", (msg) => log(msg, /joined/.test(msg) ? "line join" : "line leave"));
      socket.on("server_message", (msg) => log(msg, "line sys"));
      socket.on("chat_message", (msg) => log(msg, "line msg"));
      socket.on("name_error", (msg) => log("[name_error] " + msg, "line sys"));

      form.addEventListener("submit", (e) => {
        e.preventDefault();
        const text = input.value.trim();
        if (!text) return;
        socket.emit("admin_broadcast", { message: text });
        log("[sent] Server: " + text, "line sys");  // local echo in admin
        input.value = "";
      });
    </script>
  </body>
</html>""")


# --- Main entry ---
if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5001, use_reloader=False)

