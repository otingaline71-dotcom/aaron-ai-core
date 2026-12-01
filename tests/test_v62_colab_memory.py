# -*- coding: utf-8 -*-
"""Tests for Colab catalog/client and legacy memory migration."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from aaron_ai.config.i18n import I18nService
from aaron_ai.config.security import SecretVault
from aaron_ai.config.settings import ConfigManager
from aaron_ai.core.ai_engine import AIEngine
from aaron_ai.core.database import CoreDatabase
from aaron_ai.core.hardware_guard import HardwareGuard
from aaron_ai.core.models import HardwareProfile, LocalModelSpec
from aaron_ai.core.model_catalog import (
    auto_select_colab,
    auto_select_local,
    catalog_status,
)
from aaron_ai.core.vector_memory import VectorMemorySystem
from aaron_ai.services.colab_client import ColabClient
from aaron_ai.services.legacy_migration import _migrate_chats, _migrate_vectors
from aaron_ai.services.model_downloader import ModelDownloaderService
from aaron_ai.services.system_probe import profile_from_choice


class _MockColab(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _json(self, code, payload):
        raw = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == "/api/tags":
            self._json(200, {"models": [{"name": "huihui-coder:latest"}]})
        elif self.path == "/v1/models":
            self._json(200, {"data": [{"id": "huihui-coder:latest"}]})
        elif self.path == "/health":
            self._json(200, {"status": "ok"})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        _ = self.rfile.read(length)
        if self.path == "/v1/chat/completions":
            self._json(200, {"choices": [{"message": {"role": "assistant", "content": "OK from colab"}}]})
        elif self.path == "/api/chat":
            self._json(200, {"message": {"content": "OK from colab"}})
        elif self.path == "/api/pull":
            lines = [
                json.dumps({"status": "pulling", "total": 100, "completed": 40}),
                json.dumps({"status": "pulling", "total": 100, "completed": 100}),
                json.dumps({"status": "success"}),
            ]
            raw = ("\n".join(lines) + "\n").encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        else:
            self._json(404, {"error": "not found"})


class ColabMemoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _MockColab)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_colab_client_probe_and_chat(self):
        client = ColabClient(self.url)
        probe = client.probe()
        self.assertTrue(probe.reachable)
        self.assertIn("huihui-coder:latest", probe.models)
        content, used, err = client.chat([{"role": "user", "content": "hi"}], "auto")
        self.assertEqual(content, "OK from colab")
        self.assertIn("huihui-coder", used)
        self.assertEqual(err, "")

    def test_colab_pull_progress(self):
        client = ColabClient(self.url)
        progress = []
        ok, detail = client.pull("test-model", progress_cb=lambda f, s, d, t: progress.append(f))
        self.assertTrue(ok, detail)
        self.assertIn(1.0, progress)

    def test_auto_select(self):
        profile = {"available_ram_gb": 6.0, "total_ram_gb": 8.0, "vram_gb": 0.0}
        self.assertEqual(auto_select_local(profile).id, "huihui4b")
        self.assertEqual(auto_select_colab(["huihui-coder:latest"]).id, "huihui-coder")
        status = catalog_status(Path("/tmp"), ["huihui-coder:latest"])
        self.assertTrue(any(item["id"] == "huihui-coder" and item["available"] for item in status))

    def test_ai_engine_colab_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            cm = ConfigManager(Path(tmp))
            cm.config.colab_url = self.url
            cm.config.colab_model = "huihui-coder"
            cm.config.ai_mode = "colab"
            cm.config.colab_auto = False
            cm.save()
            vm = VectorMemorySystem(cm.vector_db_path)
            eng = AIEngine(cm, vm, I18nService("ru"))
            res = eng.generate("hello")
            self.assertEqual(res.mode_used, "colab")
            self.assertIn("OK from colab", res.text)
            vm.close()

    def test_system_detection_labels(self):
        win = profile_from_choice("windows", "Windows 7")
        self.assertTrue(win.pretty().startswith("Windows 7"))
        self.assertNotIn("Windows Windows", win.pretty())
        lin = profile_from_choice("linux", "Linux 5")
        self.assertTrue(lin.pretty().startswith("Linux 5"))
        self.assertNotIn("Linux Linux", lin.pretty())
        mac = profile_from_choice("macos", "10.13")
        self.assertTrue(mac.pretty().startswith("macOS 10.13"))

    def test_low_free_ram_still_allows_4b(self):
        fake = HardwareProfile(
            total_ram_gb=8.0,
            available_ram_gb=3.0,
            cpu_cores=4,
            has_gpu=False,
            is_online=True,
            recommended_mode="api",
        )
        with mock.patch.object(HardwareGuard, "inspect_system", return_value=fake):
            mode, notice = HardwareGuard.resolve_safe_execution_mode("local", "huihui4b", I18nService("ru"))
        self.assertEqual(mode, "local")
        self.assertIn("модель", notice.lower())

    def test_model_download_progress_and_neurons(self):
        payload = b"x" * (1024 * 1024)

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                dl = ModelDownloaderService(Path(tmp), timeout_sec=10)
                spec = LocalModelSpec(
                    tier="test", title="Test Model", repo="test/repo", filename="model.gguf",
                    ollama_tag="test", size_bytes=len(payload), ram_required_gb=1.0, description="test",
                )
                progress = []
                with mock.patch.object(dl, "get_spec", return_value=spec), \
                     mock.patch.object(dl, "download_url", return_value=f"http://127.0.0.1:{server.server_address[1]}/model.gguf"):
                    path = dl.download_model("test", progress_cb=lambda f, d, t: progress.append(f))
                self.assertTrue(path.is_file())
                self.assertAlmostEqual(progress[-1], 1.0, places=3)
                self.assertTrue((Path(tmp) / "model.gguf.neurons.py").is_file())
        finally:
            server.shutdown()
            server.server_close()

    def test_memory_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            old_v = tmp / "old_vector.db"
            conn = sqlite3.connect(old_v)
            conn.execute(
                "CREATE TABLE vector_memory (id INTEGER PRIMARY KEY, title TEXT, content TEXT, category TEXT, tags TEXT, created_at TEXT)"
            )
            conn.execute("INSERT INTO vector_memory (title, content, category, tags) VALUES (?,?,?,?)",
                         ("Old fact", "Old memory content", "legacy", "old"))
            conn.commit(); conn.close()
            vm = VectorMemorySystem(tmp / "new_vector.db")
            added = _migrate_vectors(old_v, vm)
            self.assertGreaterEqual(added, 1)
            self.assertTrue(any(n.title == "Old fact" for n in vm.list_nodes()))
            vm.close()

            old_c = tmp / "old_chats.db"
            conn = sqlite3.connect(old_c)
            conn.executescript(
                "CREATE TABLE chat_sessions (session_id TEXT PRIMARY KEY, title TEXT, created_at TEXT);"
                "CREATE TABLE chat_messages (id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, content TEXT, has_attachment INTEGER, attachment_meta TEXT, timestamp TEXT);"
            )
            conn.execute("INSERT INTO chat_sessions VALUES ('old1','Old chat','2020')")
            conn.execute("INSERT INTO chat_messages (session_id, role, content) VALUES ('old1','user','old message')")
            conn.commit(); conn.close()
            vault = SecretVault(tmp / ".master.key")
            db = CoreDatabase(tmp / "new_chats.db", vault, tmp / "backups", auto_backup=False)
            stats = _migrate_chats(old_c, db)
            self.assertEqual(stats["sessions"], 1)
            self.assertEqual(stats["messages"], 1)
            history = db.get_history("old1")
            self.assertEqual(history[0].content, "old message")
            db.close()


if __name__ == "__main__":
    unittest.main()
