"""
Testy app.py. Uruchamiają prawdziwy ThreadingHTTPServer na losowym wolnym
porcie i rozmawiają z nim po prawdziwym HTTP, więc routing, obsługa JSON,
ochrona katalogu assets/ i limity czasu są sprawdzane tak, jak zrobiłaby to
przeglądarka. Claude i usługa głosowa są zastąpione atrapami: bez kluczy i
bez internetu.

Wszystkie testy uruchomisz poleceniem:  python -m unittest -v
"""
import http.client
import json
import logging
import os
import socket
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch

import app


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        logging.disable(logging.CRITICAL)  # żeby wynik testów był czytelny
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.MeduzaHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        logging.disable(logging.NOTSET)

    def request(self, method, path, body=None, raw=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        payload = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        headers = {"Content-Type": "application/json"} if payload is not None else {}
        conn.request(method, path, body=payload, headers=headers)
        res = conn.getresponse()
        data = res.read()
        conn.close()
        return res.status, data, dict(res.getheaders())

    # ---------- strona i pliki ----------

    def test_storefront_renders_with_the_bot_name(self):
        """strona sklepu się wyświetla, z nazwą bota i bez niewypełnionych znaczników szablonu"""
        status, body, headers = self.request("GET", "/")
        text = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn("Meduza", text)
        self.assertIn("Aurora Wnętrza", text)
        self.assertNotIn("{{", text)

    def test_logo_is_served_from_assets(self):
        """logo jest serwowane z katalogu /assets/"""
        status, body, headers = self.request("GET", "/assets/logo.png")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "image/png")
        self.assertGreater(len(body), 1000)

    def test_path_traversal_is_blocked(self):
        """wyjście poza /assets/ (path traversal) jest blokowane (8 ataków)"""
        payloads = [
            "/assets/../app.py",
            "/assets/../bot_config.py",
            "/assets/..%2f..%2fapp.py",
            "/assets/....//....//app.py",
            "/assets/%2e%2e/%2e%2e/app.py",
            "/assets/../../../../../../etc/passwd",
            "/assets/./../../voice-service/main.go",
            "/assets/logo.png/../../app.py",
        ]
        for path in payloads:
            with self.subTest(path=path):
                status, body, _ = self.request("GET", path)
                self.assertEqual(status, 404)
                self.assertNotIn(b"import", body)

    def test_unknown_routes_return_404(self):
        """nieznane adresy zwracają 404, zarówno dla GET, jak i POST"""
        self.assertEqual(self.request("GET", "/nope")[0], 404)
        self.assertEqual(self.request("POST", "/nope", {})[0], 404)

    # ---------- /api/chat ----------

    def test_chat_rejects_empty_and_overlong_messages(self):
        """czat odrzuca puste i zbyt długie wiadomości"""
        self.assertEqual(self.request("POST", "/api/chat", {"message": ""})[0], 400)
        self.assertEqual(self.request("POST", "/api/chat", {"message": "x" * 2001})[0], 400)

    def test_chat_rejects_malformed_history(self):
        """czat odrzuca wadliwą historię rozmowy (7 wariantów)"""
        bad = [
            "not a list",
            123,
            {"role": "user"},
            [{"role": "user", "content": "hi"}, {"role": "wizard", "content": "x"}],
            [{"role": "user", "content": 12345}],
            [{"content": "missing role"}],
            [None],
        ]
        for history in bad:
            with self.subTest(history=history):
                status, _, _ = self.request("POST", "/api/chat", {"message": "hello", "history": history})
                self.assertEqual(status, 400)

    def test_chat_survives_a_body_that_is_not_json(self):
        """ciało żądania, które nie jest JSON-em, dostaje czyste 400, a nie awarię"""
        status, _, _ = self.request("POST", "/api/chat", raw=b"not json at all")
        self.assertEqual(status, 400)
        self.assertEqual(self.request("GET", "/")[0], 200)  # serwer nadal żyje

    def test_oversized_body_is_refused(self):
        """zbyt duże ciało żądania jest odrzucane bez wczytywania go"""
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.putrequest("POST", "/api/chat")
        conn.putheader("Content-Type", "application/json")
        conn.putheader("Content-Length", str(app.MAX_BODY_BYTES + 1))
        conn.endheaders()
        conn.send(b'{"message": "hi"}')
        res = conn.getresponse()
        res.read()
        conn.close()
        self.assertEqual(res.status, 400)

    def test_chat_falls_back_to_demo_mode_without_a_key(self):
        """bez ANTHROPIC_API_KEY czat odpowiada w oznaczonym trybie demo"""
        with patch.dict(os.environ):
            os.environ.pop("ANTHROPIC_API_KEY", None)
            status, body, _ = self.request("POST", "/api/chat", {"message": "hello"})
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(data["demo_mode"])
        self.assertIn("ANTHROPIC_API_KEY", data["reply"])

    def test_chat_passes_the_claude_reply_through(self):
        """odpowiedź Claude wraca do przeglądarki, a historia trafia do Claude"""
        history = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello!"}]
        with patch.object(app.claude_service, "get_reply", return_value={"reply": "Wysyłamy w 2-4 dni.", "tool_used": None}) as mocked:
            status, body, _ = self.request("POST", "/api/chat", {"message": "shipping?", "history": history})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["reply"], "Wysyłamy w 2-4 dni.")
        mocked.assert_called_once_with("shipping?", history)

    # ---------- /api/tts ----------

    def test_tts_is_503_when_the_voice_service_is_down(self):
        """głos degraduje się łagodnie (503), gdy usługa w Go nie działa"""
        with patch.object(app.elevenlabs_service, "VOICE_SERVICE_URL", "http://127.0.0.1:9"):
            status, body, _ = self.request("POST", "/api/tts", {"text": "hello"})
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["error"], "voice_not_configured")

    def test_tts_streams_audio_from_the_voice_service(self):
        """dźwięk z usługi głosowej wraca jako audio/mpeg"""
        with patch.object(app.elevenlabs_service, "text_to_speech", return_value=b"FAKE_MP3"):
            status, body, headers = self.request("POST", "/api/tts", {"text": "hello"})
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "audio/mpeg")
        self.assertEqual(body, b"FAKE_MP3")

    def test_tts_rejects_empty_and_overlong_text(self):
        """odczyt głosowy odrzuca pusty i zbyt długi tekst"""
        self.assertEqual(self.request("POST", "/api/tts", {"text": ""})[0], 400)
        self.assertEqual(self.request("POST", "/api/tts", {"text": "a" * 2001})[0], 400)

    # ---------- limity czasu ----------

    def test_slow_client_is_cut_off(self):
        """klient, który zawiesza się w połowie żądania, jest odcinany po czasie, zamiast blokować wątek"""
        with patch.object(app.MeduzaHandler, "timeout", 1):
            sock = socket.create_connection(("127.0.0.1", self.port), timeout=6)
            sock.sendall(b'POST /api/chat HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nContent-Length: 100\r\n\r\n{"mess')
            started = time.time()
            sock.recv(4096)  # serwer po ~1 s odpowiada albo zamyka połączenie
            elapsed = time.time() - started
            sock.close()
        self.assertLess(elapsed, 4)


if __name__ == "__main__":
    unittest.main()
