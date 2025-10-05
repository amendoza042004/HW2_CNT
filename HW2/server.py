from flask import Flask, request
from flask_socketio import SocketIO, emit, disconnect
import signal
import logging

# --- Disable Flask logs ---
logging.getLogger('werkzeug').disabled = True

# --- Flask & SocketIO setup ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins="*")
app.logger.disabled = True

# Track connected client (only one allowed)
clients = {}

# --- Socket.IO events ---

@socketio.on('connect')
def handle_connect():
    session_id = request.sid

    # If someone is already connected, silently reject the new one
    if clients:
        disconnect(session_id)
        return

    # Otherwise accept connection
    clients[session_id] = {"name": None}
    print(f"Client connected (awaiting name) from {request.remote_addr}")

@socketio.on('disconnect')
def handle_disconnect():
    session_id = request.sid
    if session_id in clients:
        name = clients[session_id].get("name") or "Unnamed client"
        print(f"Client {name} has left the chatroom.")
        del clients[session_id]

@socketio.on('set_name')
def handle_set_name(data):
    session_id = request.sid
    name = data.get("display_name", None)

    if not name:
        return  # silently ignore

    clients[session_id]['name'] = name
    print(f"Client {name} connected from ({request.remote_addr}, {request.environ.get('REMOTE_PORT')})")
    emit("server_message", f"Welcome {name}! You may start chatting.", to=session_id)

@socketio.on('chat_message')
def handle_chat_message(data):
    session_id = request.sid
    name = clients[session_id].get('name', 'Anonymous')
    message = data.get('message', '')

    if message.strip().lower() == "quit":
        print(f"{name} disconnected via 'quit'.")
        disconnect(session_id)
        return

    print(f"{name}: {message}")
    emit("server_message", f"Server: {message}", to=session_id)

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

# --- Main entry ---
if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5001, use_reloader=False)
