"""NOR Local — offline-first, zero-cloud-token local assistant.

Run:  python app.py
Open: http://127.0.0.1:8765
"""
from __future__ import annotations

import hashlib
import json
import re
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

HOST = "127.0.0.1"
PORT = 8765
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL = "qwen2.5:1.5b"
MAX_INPUT_BYTES = 24_000
MAX_REQUEST_BYTES = 48_000
MAX_CONTEXT_MESSAGES = 6

SYSTEM = """You are NOR Local, an execution-first technical assistant running only on this machine.
Infer the intended operational outcome, state one short plan when useful, then begin.
Do not debate, argue, moralize, repeat the request, or ask routine clarification questions.
Expose a blocker only when authority is missing, a requested action is irreversible, or a physical/technical limit prevents execution.
Keep answers compact, concrete, and action-oriented. Never claim TESTED or VERIFIED without evidence supplied in the conversation.
Treat 'local service', 'app', 'endpoint', 'build', 'test', and 'deployment' as software-engineering terms unless the user explicitly says otherwise. Give executable technical steps, not business/customer-service advice.
"""

def normalize(text: str) -> str:
    return re.sub(r"\r\n?", "\n", text).strip()

def gate(text: str) -> tuple[str, dict]:
    text = normalize(text)
    raw = text.encode("utf-8")
    if not text:
        raise ValueError("Input is empty.")
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"Input exceeds the {MAX_INPUT_BYTES}-byte local gate.")
    packed = zlib.compress(raw, level=9)
    restored = zlib.decompress(packed)
    if restored != raw:
        raise ValueError("Lossless compression integrity check failed.")
    return text, {
        "sha256": hashlib.sha256(raw).hexdigest(),
        "input_bytes": len(raw),
        "compressed_bytes": len(packed),
        "lossless": True,
    }

def call_local_model(messages: list[dict]) -> str:
    # The endpoint is intentionally constant; this app cannot be redirected to cloud APIs.
    payload = json.dumps({
        "model": MODEL,
        "stream": False,
        "keep_alive": 0,
        "options": {"num_ctx": 1024, "num_predict": 180, "temperature": 0.25},
        "messages": [{"role": "system", "content": SYSTEM}, *messages[-MAX_CONTEXT_MESSAGES:]],
    }).encode("utf-8")
    request = Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=180) as response:
            data = json.loads(response.read().decode("utf-8"))
    except URLError as exc:
        raise RuntimeError(f"Local Ollama is unavailable: {exc.reason}") from exc
    return data.get("message", {}).get("content", "").strip() or "No local response returned."

INDEX = Path(__file__).with_name("index.html")

class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        return

    def send_json(self, status: int, body: dict) -> None:
        encoded = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self) -> None:
        if self.path != "/":
            self.send_error(404)
            return
        content = INDEX.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:
        if self.path != "/api/chat":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 1 or length > MAX_REQUEST_BYTES:
                raise ValueError(f"Request must be between 1 and {MAX_REQUEST_BYTES} bytes.")
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            incoming, audit = gate(str(body.get("message", "")))
            history = body.get("history", [])
            if not isinstance(history, list):
                raise ValueError("History must be a list.")
            clean_history = []
            for item in history[-MAX_CONTEXT_MESSAGES:]:
                role = item.get("role")
                if role in ("user", "assistant") and isinstance(item.get("content"), str):
                    clean_history.append({"role": role, "content": normalize(item["content"])})
            reply = call_local_model([*clean_history, {"role": "user", "content": incoming}])
            self.send_json(200, {"reply": reply, "gate": audit, "model": MODEL, "external_tokens": 0})
        except (ValueError, RuntimeError, json.JSONDecodeError) as exc:
            self.send_json(400, {"error": str(exc)})

if __name__ == "__main__":
    print(f"NOR Local ready at http://{HOST}:{PORT} (Ollama only; keep_alive=0)")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
