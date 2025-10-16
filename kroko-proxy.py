#!/usr/bin/env python3

import asyncio
import websockets
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading

messages_history = []

# --- WebSocket server ---
async def handle_client(websocket):
    global messages_history
    async for message in websocket:
        try:
            data = json.loads(message)
            print("📩 Received JSON:", json.dumps(data, indent=2))
            messages_history.append(data)
        except json.JSONDecodeError:
            print("⚠️ Invalid JSON:", message)
            messages_history.append({"error": "Invalid JSON", "raw": message})

async def start_websocket_server():
    print("🚀 WebSocket listening on ws://localhost:8000")
    async with websockets.serve(handle_client, "localhost", 8000):
        await asyncio.Future()

# --- HTML page (chat view) ---
HTML_PAGE = """
<!DOCTYPE html>
<html lang="bg">
<head>
  <meta charset="UTF-8">
  <title>Live JSON Chat</title>
  <style>
    body {
      font-family: sans-serif;
      background: #121212;
      color: #eee;
      padding: 20px;
      margin: 0;
    }
    h1 {
      color: #00ff99;
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 15px;
    }
    button {
      background: #00ff99;
      border: none;
      color: #111;
      font-weight: bold;
      padding: 6px 12px;
      border-radius: 8px;
      cursor: pointer;
      transition: background 0.3s;
    }
    button:hover { background: #00cc77; }
    #chat {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .msg {
      max-width: 70%;
      padding: 10px;
      border-radius: 10px;
      word-wrap: break-word;
      white-space: pre-wrap;
      line-height: 1.4;
    }
    .left { align-self: flex-start; background: #2d2d2d; border-left: 4px solid #00ff99; }
    .right { align-self: flex-end; background: #1a3d2f; border-right: 4px solid #00ccff; }
    .meta {
      font-size: 0.8em;
      color: #aaa;
      margin-bottom: 3px;
    }
    .timestamp {
      color: #888;
      font-size: 0.9em;
      margin-bottom: 10px;
    }
  </style>
</head>
<body>
  <h1>💬 Kroko Chat <button onclick="clearHistory()">🧹 Clear</button></h1>
  <p class="timestamp">The last refresh: <span id="time"></span></p>
  <div id="chat"></div>

  <script>
    async function loadMessages() {
      const res = await fetch('/data');
      const msgs = await res.json();
      const chat = document.getElementById('chat');
      chat.innerHTML = '';

      msgs.slice().forEach((m) => {
        let txt = '';
        let sender = m.src || '?';
        let receiver = m.dst || '?';
        let type = m.type || '';
        let side = (type === 'local') ? 'left' : 'right';

        if (m.original_msg) {
          if (typeof m.original_msg === 'string') txt = m.original_msg;
          else if (m.original_msg.text) txt = m.original_msg.text;
          else txt = JSON.stringify(m.original_msg);
        }

        // Ако original_msg е escape-нат JSON стринг
        try {
          const parsed = JSON.parse(txt);
          if (parsed.text) txt = parsed.text;
        } catch {}

        const meta = document.createElement('div');
        meta.className = 'meta';
        meta.textContent = `${sender} → ${receiver} (${type})`;

        const bubble = document.createElement('div');
        bubble.className = `msg ${side}`;
        bubble.textContent = txt;

        const wrapper = document.createElement('div');
        wrapper.appendChild(meta);
        wrapper.appendChild(bubble);
        chat.appendChild(wrapper);
      });

      document.getElementById('time').textContent = new Date().toLocaleTimeString();
      chat.scrollTop = chat.scrollHeight;
    }

    async function clearHistory() {
      await fetch('/clear', { method: 'POST' });
      await loadMessages();
    }

    loadMessages();
    setInterval(loadMessages, 2000);
  </script>
</body>
</html>
"""

# --- HTTP server ---
class SimpleHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # stop HTTP logging
        return

    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))
        elif self.path == '/data':
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(messages_history[-200:], ensure_ascii=False).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        global messages_history
        if self.path == '/clear':
            messages_history = []
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"status": "cleared"}')
        else:
            self.send_response(404)
            self.end_headers()

def start_http_server():
    print("🌐 HTTP server running at http://localhost:5000")
    httpd = HTTPServer(("localhost", 5000), SimpleHandler)
    httpd.serve_forever()

# --- Starting... ---
if __name__ == "__main__":
    http_thread = threading.Thread(target=start_http_server, daemon=True)
    http_thread.start()
    asyncio.run(start_websocket_server())
