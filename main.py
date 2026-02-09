from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

app = FastAPI()


class ConnectionManager:
    def __init__(self):
        self.connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.connections.remove(websocket)

    async def broadcast(self, message: str):
        for conn in self.connections:
            await conn.send_text(message)


manager = ConnectionManager()

html = """
<!DOCTYPE html>
<html>
<body>
    <h1>WebSocket Chat</h1>
    <form onsubmit="sendMessage(event)">
        <label>Username: </label>
        <input type="text" id="username" value="user1"/>
        <br><br>
        <input type="text" id="messageText" autocomplete="off" placeholder="Type a message..."/>
        <button>Send</button>
    </form>
    <ul id="messages"></ul>
    <script>
        let ws = null;
        const usernameInput = document.getElementById("username");

        function connect() {
            const name = usernameInput.value;
            ws = new WebSocket(`ws://${location.host}/ws/${name}`);
            ws.onmessage = function(event) {
                const li = document.createElement("li");
                li.textContent = event.data;
                document.getElementById("messages").appendChild(li);
            };
            ws.onclose = function() {
                const li = document.createElement("li");
                li.textContent = "Disconnected.";
                li.style.color = "red";
                document.getElementById("messages").appendChild(li);
            };
            usernameInput.disabled = true;
        }

        function sendMessage(event) {
            event.preventDefault();
            if (!ws) connect();
            const input = document.getElementById("messageText");
            if (ws.readyState === WebSocket.OPEN) {
                ws.send(input.value);
                input.value = "";
            }
        }

        connect();
    </script>
</body>
</html>
"""


@app.get("/")
async def get():
    return HTMLResponse(html)


@app.websocket("/ws/{username}")
async def chat(websocket: WebSocket, username: str):
    await manager.connect(websocket)
    await manager.broadcast(f"{username} joined")
    try:
        while True:
            data = await websocket.receive_text()
            await manager.broadcast(f"{username}: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast(f"{username} left")
