from flask import Flask, request
from flask_socketio import SocketIO, emit, disconnect
import signal
import logging

# Turn off all Flask logs

# --- Flask & SocketIO setup ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins="*")
logging.getLogger('werkzeug').disabled = True
app.logger.disabled = True

# Track connected clients
clients = {}

# --- Socket.IO events ---

@socketio.on('connect')
def handle_connect():
    session_id = request.sid
    clients[session_id] = {"name": None}

@socketio.on('disconnect')
def handle_disconnect():
    session_id = request.sid
    if session_id in clients:
        print(f"Client {clients[session_id]['name']} has left the chatroom.")
        del clients[session_id]

@socketio.on('set_name')
def handle_set_name(data):
    session_id = request.sid
    name = data.get("display_name", None)
    
    if not name:
        # Ignore empty names
        emit("server_message", "Display name cannot be empty.", to=session_id)
        return

    clients[session_id]['name'] = name
    print(f"Client {name} connected from ({request.remote_addr}, {request.environ.get('REMOTE_PORT')})")
    emit("server_message", f"Welcome {name}! You may start chatting.", to=session_id)


@socketio.on('chat_message')
def handle_chat_message(data):
    session_id = request.sid
    name = clients[session_id].get('name', 'Anonymous')
    message = data.get('message', '')

    if message.strip().lower() == "quit":
        emit("server_message", f"Client {name} has left the chatroom.", broadcast=True, to=session_id)
        disconnect(session_id)
        return

    print(f"{name}: {message}")
    
    #emit("server_message", f"{name}: {message}", broadcast=True, include_self=False)


# --- Graceful shutdown ---
def shutdown_handler(sig, frame):
    print("\nServer shutting down. Disconnecting clients...")
    for sesion_id in list(clients.keys()):
        disconnect(sesion_id)
    socketio.stop()

signal.signal(signal.SIGINT, shutdown_handler)   # Ctrl+C
signal.signal(signal.SIGTERM, shutdown_handler)  # kill/stop

# --- HTTP route (optional) ---
@app.route("/")
def index():
    return "SocketIO server running."

# --- Main entry ---
if __name__ == "__main__":
    # run without Flask reloader so signals work properly
    socketio.run(app, host="0.0.0.0", port=5001)
