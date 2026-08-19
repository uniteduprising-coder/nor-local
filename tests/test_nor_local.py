"""Low-footprint test environment for NOR Local.

No third-party package, model load, network access, or disk fixture is used.
The one successful chat-path test replaces model inference with a deterministic
in-process stub so it tests the gate/API contract without consuming GPU/CPU.
"""
from __future__ import annotations

import http.client
import json
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app  # noqa: E402


class NorTestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = app.ThreadingHTTPServer((app.HOST, 0), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, method: str, path: str, body: bytes = b"", content_type: str = "application/json"):
        connection = http.client.HTTPConnection(app.HOST, self.port, timeout=5)
        connection.request(method, path, body=body, headers={"Content-Type": content_type})
        response = connection.getresponse()
        payload = response.read()
        connection.close()
        return response.status, payload

    def test_ui_loads_with_nor_identity(self) -> None:
        status, body = self.request("GET", "/", content_type="text/plain")
        self.assertEqual(status, 200)
        self.assertIn(b"NOR", body)
        self.assertIn(b"EXECUTION-FIRST", body)

    def test_empty_input_is_rejected(self) -> None:
        status, body = self.request("POST", "/api/chat", b'{"message":"   ","history":[]}')
        self.assertEqual(status, 400)
        self.assertIn(b"Input is empty", body)

    def test_malformed_json_is_rejected(self) -> None:
        status, body = self.request("POST", "/api/chat", b"not-json")
        self.assertEqual(status, 400)
        self.assertIn(b"error", body)

    def test_oversized_http_body_is_rejected_before_reading(self) -> None:
        connection = http.client.HTTPConnection(app.HOST, self.port, timeout=5)
        connection.putrequest("POST", "/api/chat")
        connection.putheader("Content-Type", "application/json")
        connection.putheader("Content-Length", str(app.MAX_REQUEST_BYTES + 1))
        connection.endheaders()
        response = connection.getresponse()
        body = response.read()
        connection.close()
        self.assertEqual(response.status, 400)
        self.assertIn(b"Request must be", body)

    def test_gated_chat_contract_without_model_load(self) -> None:
        with patch.object(app, "call_local_model", return_value="deterministic test reply"):
            status, body = self.request("POST", "/api/chat", b'{"message":"test an endpoint","history":[]}')
        parsed = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(parsed["reply"], "deterministic test reply")
        self.assertEqual(parsed["external_tokens"], 0)
        self.assertTrue(parsed["gate"]["lossless"])
        self.assertEqual(len(parsed["gate"]["sha256"]), 64)


class NorUnitTests(unittest.TestCase):
    def test_lossless_gate_preserves_exact_utf8_bytes(self) -> None:
        text, audit = app.gate(" NOR\r\n✓  ")
        self.assertEqual(text, "NOR\n✓")
        self.assertTrue(audit["lossless"])
        self.assertEqual(audit["input_bytes"], len(text.encode("utf-8")))

    def test_gate_rejects_oversized_payload(self) -> None:
        with self.assertRaisesRegex(ValueError, "exceeds"):
            app.gate("x" * (app.MAX_INPUT_BYTES + 1))

    def test_inference_is_loopback_only_and_unloaded_after_response(self) -> None:
        self.assertEqual(app.HOST, "127.0.0.1")
        self.assertTrue(app.OLLAMA_URL.startswith("http://127.0.0.1:"))
        source = Path(app.__file__).read_text(encoding="utf-8")
        self.assertIn('"keep_alive": 0', source)
        self.assertIn("MAX_REQUEST_BYTES", source)
        self.assertNotIn("api.openai.com", source)
        self.assertNotIn("api.anthropic.com", source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
