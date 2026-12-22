"""Sits between the phone page and Cosmos 3 Edge (served by vLLM). Standard library only.

Run:  python3 cosmos_bridge.py YOUR_SECRET_KEY
"""
import base64
import json
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VLLM_URL = "http://localhost:8000/v1/chat/completions"
MODEL = "nvidia/Cosmos3-Edge"
PORT = 9000
KEY = sys.argv[1] if len(sys.argv) > 1 else ""

PROMPT = (
    "This is the view from a small ground robot. List only things close enough to "
    "block its path. Reply with one line, items as name:position separated by commas, "
    "where position is left, centre or right. Use names such as person, animal, "
    "vehicle, stairs, tree, rock, plant, wall. If nothing is in the way, reply none."
)


def ask_cosmos(jpeg):
    image = "data:image/jpeg;base64," + base64.b64encode(jpeg).decode()
    body = {
        "model": MODEL,
        "max_tokens": 60,
        "temperature": 0,
        "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": image}},
            {"type": "text", "text": PROMPT},
        ]}],
    }
    request = urllib.request.Request(
        VLLM_URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["choices"][0]["message"]["content"]


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, data=None):
        self.send_response(code)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Key")
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        if data is not None:
            self.wfile.write(json.dumps(data).encode())

    def do_OPTIONS(self):
        self.reply(204)

    def do_POST(self):
        if self.path != "/describe":
            return self.reply(404, {"error": "not found"})
        if self.headers.get("X-Key") != KEY:
            return self.reply(401, {"error": "wrong key"})
        length = int(self.headers.get("Content-Length", 0))
        if not 0 < length <= 1_000_000:
            return self.reply(413, {"error": "bad image size"})
        try:
            self.reply(200, {"text": ask_cosmos(self.rfile.read(length))})
        except Exception as error:
            self.reply(502, {"error": str(error)})


if __name__ == "__main__":
    if not KEY:
        sys.exit("Give a secret key: python3 cosmos_bridge.py YOUR_SECRET_KEY")
    print(f"Bridge listening on port {PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
