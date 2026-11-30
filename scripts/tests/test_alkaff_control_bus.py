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
        for command in ("scene", "chat", "gift", "variant"):
            serve.control_append("live", {
                "source": "namlah-alkaff-console",
                "channel": "live",
                "command": command,
                "payload": {},
            })

        boot = serve.control_poll("live", "-1", "40")
        self.assertEqual(boot["cursor"], 4)
        self.assertEqual(boot["commands"], [])

        first = serve.control_poll("live", "0", "1")
        self.assertEqual([item["seq"] for item in first["commands"]], [1])
        self.assertEqual(first["cursor"], 1)

        second = serve.control_poll("live", "1", "2")
        self.assertEqual([item["seq"] for item in second["commands"]], [2, 3])
        self.assertEqual(second["cursor"], 3)

        third = serve.control_poll("live", "3", "40")
        self.assertEqual([item["seq"] for item in third["commands"]], [4])
        self.assertEqual(third["cursor"], 4)

        idle = serve.control_poll("live", "4", "40")
        self.assertEqual(idle["commands"], [])
        self.assertEqual(idle["cursor"], 4)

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
            "quoteUrl": "/quote/ALK-TEST?brand=alkaff",
            "brand": "alkaff",
            "rewardId": "R-1",
        })
        state = serve.control_read("live")["state"]
        self.assertEqual(state["scene"], "mix")
        self.assertEqual(state["status"], "MENCOCOKKAN")
        self.assertEqual(state["products"], 7)
        self.assertEqual(state["quoteUrl"], "/quote/ALK-TEST?brand=alkaff")
        self.assertEqual(state["brand"], "alkaff")
        self.assertEqual(state["rewardId"], "R-1")
        self.assertEqual(state["theme"], "—")  # default tetap lolos ke konsol

    def test_theater_commands_are_accepted(self):
        theater_commands = (
            "viewer", "bottle", "zoom", "bottleExit", "zoomOut", "racks",
            "cameraZoomIn", "cameraZoomOut", "shape", "previewBottle",
            "fillBottle", "serveGift", "engagement",
        )
        for command in theater_commands:
            result = serve.control_append("live", {
                "source": "namlah-scent-console",
                "command": command,
                "payload": {},
            })
            self.assertTrue(result["ok"], command)

        polled = serve.control_poll("live", "0", str(len(theater_commands)))
        self.assertEqual(
            [item["command"] for item in polled["commands"]],
            list(theater_commands),
        )

    def test_engagement_command_does_not_enable_live_capability(self):
        result = serve.control_append("live", {
            "source": "namlah-scent-console",
            "command": "engagement",
            "payload": {"kind": "welcome", "username": "viewer_baru"},
        })
        self.assertTrue(result["ok"])

        polled = serve.control_poll("live", "0", "10")
        self.assertEqual(polled["commands"][0]["command"], "engagement")

        capabilities = serve.alkaff_capabilities()
        self.assertIn("engagement", capabilities["commands"])
        self.assertFalse(capabilities["liveQueue"])
        for key in ("giftQueue", "liveEvents", "avatarProxy",
                    "liveConnector", "liveQueue"):
            self.assertIs(capabilities["features"][key], False, key)

        state = serve.control_read("live")["state"]
        self.assertNotIn("liveConnector", state)
        self.assertEqual(state["giftQueue"], 0)

    def test_theater_state_fields_are_persisted(self):
        initial = serve.control_read("live")["state"]
        self.assertEqual(initial["mixFill"], 0)
        self.assertEqual(initial["labelUser"], "penonton")
        self.assertEqual(initial["bottleShape"], 1)
        self.assertEqual(initial["layout"], "horizontal")
        self.assertEqual(initial["cameraZoom"], 1.0)
        self.assertIs(initial["auto"], False)
        self.assertEqual(initial["quality"], "auto")
        self.assertIs(initial["webgl"], False)
        self.assertEqual(initial["giftQueue"], 0)

        serve.control_publish("live", {
            "source": "alkaff-app",
            "mixFill": 64,
            "labelUser": "viewer_demo",
            "bottleShape": 17,
            "layout": "vertical",
            "cameraZoom": 1.75,
            "auto": True,
            "quality": "high",
            "webgl": True,
            "giftQueue": 3,
            "tidakDikenal": "diabaikan",
        })
        state = serve.control_read("live")["state"]
        self.assertEqual(state["mixFill"], 64)
        self.assertEqual(state["labelUser"], "viewer_demo")
        self.assertEqual(state["bottleShape"], 17)
        self.assertEqual(state["layout"], "vertical")
        self.assertEqual(state["cameraZoom"], 1.75)
        self.assertIs(state["auto"], True)
        self.assertEqual(state["quality"], "high")
        self.assertIs(state["webgl"], True)
        self.assertEqual(state["giftQueue"], 3)
        self.assertNotIn("tidakDikenal", state)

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
        (self.www / "quote.html").write_text(
            '<h1 id="quote-name"> quotation </h1>', encoding="utf-8"
        )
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

    def test_capabilities_over_http(self):
        status, payload = self._request("GET", "/alkaff/api/capabilities")
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["brand"], "alkaff")
        self.assertEqual(payload["service"], "alkaff-scent-theater")
        self.assertFalse(payload["liveQueue"])
        self.assertEqual(payload["contract"], {
            "state": "flat",
            "cursorStart": -1,
            "controlPath": "/alkaff/control",
            "statePath": "/alkaff/control/state",
        })
        self.assertEqual(payload["contractState"], "flat")
        self.assertEqual(payload["stateMode"], "flat")
        self.assertEqual(payload["cursorStart"], -1)
        for key in ("giftQueue", "liveEvents", "avatarProxy", "liveConnector", "liveQueue"):
            self.assertIs(payload["features"][key], False, key)
        self.assertTrue(payload["features"]["catalog"])
        self.assertTrue(payload["features"]["batch"])
        self.assertTrue(payload["features"]["presets"])
        for command in ("viewer", "bottle", "racks", "previewBottle", "cameraZoomIn", "serveGift", "engagement"):
            self.assertIn(command, payload["commands"], command)
        self.assertEqual(payload["coinTiers"], [1, 2, 5, 10, 20])
        self.assertEqual(payload["shapeCount"], 100)
        self.assertEqual(payload["emptyRackCount"], 50)
        self.assertEqual(payload["quality"], ["auto", "low", "medium", "high", "ultra"])
        self.assertEqual(payload["orientations"], ["auto", "vertical", "horizontal"])
        self.assertEqual(payload["limits"]["bodyBytes"], 262144)

        status, rejected = self._request("POST", "/alkaff/api/capabilities", {})
        self.assertEqual(status, 405)

    def test_theater_command_over_http(self):
        status, posted = self._request("POST", "/alkaff/control", {
            "source": "namlah-scent-console",
            "channel": "live",
            "command": "previewBottle",
            "payload": {"number": 12, "zoom": True},
        })
        self.assertEqual(status, 200)
        self.assertEqual(posted["head"], 1)

        status, polled = self._request("GET", "/alkaff/control?channel=live&since=0")
        self.assertEqual(status, 200)
        self.assertEqual(polled["commands"][0]["command"], "previewBottle")
        self.assertEqual(polled["commands"][0]["payload"]["number"], 12)

    def test_quote_roundtrip_over_http(self):
        status, created = self._request("POST", "/alkaff/api/quote", {
            "productId": "ALK-P-012",
            "name": "Alkaff Zam Zam",
            "variant": "EDP",
            "family": "Parfum",
            "notes": {"top": ["bergamot"]},
            "price": None,
            "cta": "ZAMZAM",
            "userId": "viewer_demo",
        })
        self.assertEqual(status, 200)
        self.assertTrue(created["id"].startswith("ALK-"))
        self.assertIn("?brand=alkaff", created["url"])

        quote_id = created["id"]
        status, fetched = self._request("GET", f"/alkaff/api/quote/{quote_id}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["name"], "Alkaff Zam Zam")
        self.assertEqual(fetched["priceNote"], "Harga belum tersedia di katalog; silakan DM kak untuk harga resmi.")

    def test_quote_page_served_for_quote_path(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("GET", "/quote/ALK-TEST?brand=alkaff")
        response = conn.getresponse()
        body = response.read().decode("utf-8")
        status = response.status
        conn.close()
        self.assertEqual(status, 200)
        self.assertIn('id="quote-name"', body)


if __name__ == "__main__":
    unittest.main()
