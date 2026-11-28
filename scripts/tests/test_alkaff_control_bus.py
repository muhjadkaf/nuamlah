#!/usr/bin/env python3
"""Tes kontrak bus kontrol Alkaff yang dipakai konsol dan theater."""
import http.client
import importlib.util
import json
import tempfile
import threading
import unittest
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location(
    "deploy_serve", _REPO_ROOT / "deploy" / "serve.py"
)
serve = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(serve)


class AlkaffControlBusTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = Path(self.tmp.name) / "alkaff-control.json"
        serve.ALKAFF_CONTROL_STATE = str(self.state)

    def tearDown(self):
        self.tmp.cleanup()

    def test_bootstrap_then_poll_with_cursor(self):
        for command in ("scene", "chat"):
            serve.control_append("live", {
                "source": "namlah-alkaff-console",
                "channel": "live",
                "command": command,
                "payload": {},
            })

        boot = serve.control_poll("live", "-1", "40")
        self.assertEqual(boot["cursor"], 2)
        self.assertEqual(boot["commands"], [])

        first = serve.control_poll("live", "0", "1")
        self.assertEqual([item["seq"] for item in first["commands"]], [1])
        self.assertEqual(first["cursor"], 1)

        second = serve.control_poll("live", "1", "40")
        self.assertEqual([item["seq"] for item in second["commands"]], [2])
        self.assertEqual(second["cursor"], 2)

        idle = serve.control_poll("live", "2", "40")
        self.assertEqual(idle["commands"], [])
        self.assertEqual(idle["cursor"], 2)

    def test_state_defaults_and_publish(self):
        initial = serve.control_read("live")["state"]
        self.assertEqual(initial["scene"], "boot")
        self.assertEqual(initial["presenterMode"], "autopilot")
        self.assertFalse(initial["split"])

        serve.control_publish("live", {
            "source": "alkaff-app",
            "scene": "mix",
            "status": "MENCOCOKKAN",
            "products": 7,
            "rewardId": "R-1",
        })
        state = serve.control_read("live")["state"]
        self.assertEqual(state["scene"], "mix")
        self.assertEqual(state["status"], "MENCOCOKKAN")
        self.assertEqual(state["products"], 7)
        self.assertEqual(state["rewardId"], "R-1")
        self.assertEqual(state["theme"], "—")  # default tetap lolos ke konsol

    def test_validation(self):
        with self.assertRaises(serve.ControlError) as bad_channel:
            serve.control_append("bad/channel", {"command": "scene"})
        self.assertEqual(bad_channel.exception.status, 400)

        with self.assertRaises(serve.ControlError) as bad_command:
            serve.control_append("live", {"command": "unknown"})
        self.assertEqual(bad_command.exception.status, 400)

        with self.assertRaises(serve.ControlError) as bad_since:
            serve.control_poll("live", "bukan-angka", "40")
        self.assertEqual(bad_since.exception.status, 400)


class AlkaffControlHttpTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.www = Path(self.tmp.name) / "www"
        self.www.mkdir()
        (self.www / "index.html").write_text("ok", encoding="utf-8")
        serve.WWW = str(self.www)
        serve.ALKAFF_CONTROL_STATE = str(Path(self.tmp.name) / "alkaff-control.json")
        serve.ALKAFF_CONTROL_ENABLED = True
        self.server = serve.Server(("127.0.0.1", 0), serve.Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_address[1]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.tmp.cleanup()

    def _request(self, method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Content-Type": "application/json"} if body is not None else {}
        conn.request(method, path, body=json.dumps(body) if body else None, headers=headers)
        response = conn.getresponse()
        payload = response.read().decode("utf-8")
        status = response.status
        conn.close()
        return status, json.loads(payload)

    def test_control_roundtrip_over_http(self):
        status, state = self._request("GET", "/alkaff/control/state?channel=live")
        self.assertEqual(status, 200)
        self.assertEqual(state["state"]["scene"], "boot")

        status, posted = self._request("POST", "/alkaff/control", {
            "source": "namlah-alkaff-console",
            "channel": "live",
            "command": "scene",
            "payload": {"scene": "mix"},
        })
        self.assertEqual(status, 200)
        self.assertEqual(posted["head"], 1)

        status, polled = self._request("GET", "/alkaff/control?channel=live&since=0")
        self.assertEqual(status, 200)
        self.assertEqual(len(polled["commands"]), 1)
        self.assertEqual(polled["commands"][0]["payload"]["scene"], "mix")
        self.assertEqual(polled["cursor"], 1)


if __name__ == "__main__":
    unittest.main()
