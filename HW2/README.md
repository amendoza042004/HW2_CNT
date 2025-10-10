## Setup & run instructions: ##

This application uses multiple programs to demonstrate multi-TCP connections:
*server.py* runs the server in the backend and *App.jsx* in the tcp-chatroom project directory runs the frontend.

- Frontend includes: (GUI & client side)
    - App.jsx — main chatroom interface

    - Admin.jsx — admin monitor interface (view logs, users, and announcements)

- To run this application: 
    - (Optional but recommended) Create and activate a virtual environment for Python dependencies:

        *python -m venv venv*

        On macOS/Linux:
        *source venv/bin/activate*

        On Windows:
        *venv\Scripts\activate*

        Then install dependencies:
        *pip install flask flask-socketio*
    - Open two terminals, in one switch to the react application (tcp-chatroom)
    - Run npm install, followed by npm run dev
    - The front-end should be running under port number *5173*
    - In the second terminal, verify you're in the correct directory
    - To make sure, use *ls* command
    - To run server side, run *python server.py* or *python3 server.py* if you are using macOS
    - server.py should be running under port *5001*
    - server side is now awaiting for connections to be established
    

- On Client Side:
    - To host two clients open **muliple tabs** with the same local host url
    - Enter a name to give the client(s) a name and to establish a connection
    - Each new tab (with name entered) = is a new client
    - Client will be welcomed
    - Client(s) can type messages which will be echoed to all clients
    - To exit the chatroom clients may enter *"quit"*(case-insensitive)
    - Advises server side they have exited and connection is closed

- Os Server Admin GUI:

    - You can monitor all server activity and send announcements using either of the following:

    React Admin Panel (Admin.jsx)

    Open **http://localhost:5173/admin**