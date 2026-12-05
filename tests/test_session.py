import unittest

from tests.fakes import MemoryStore, Opener, Reply
from typetype import instance
from typetype.client import Client
from typetype.device_login import DeviceLogin


class InstanceTest(unittest.TestCase):
    def test_finds_the_api_under_the_origin(self):
        seen = []

        def fetch(url):
            seen.append(url)
            return (200, b'{"apiVersion": 1}') if url == "https://tt.example/api/instance" else (404, b"")

        self.assertEqual(("ok", "https://tt.example/api/"), instance.discover(" tt.example/watch?v=1 ", fetch))
        self.assertEqual(["https://tt.example/api/instance"], seen)

    def test_falls_back_to_the_root_and_refuses_other_versions(self):
        self.assertEqual(("ok", "http://10.0.0.2:8080/"),
                         instance.discover("http://10.0.0.2:8080", lambda u: (200, b'{"apiVersion": 1}')
                                           if u == "http://10.0.0.2:8080/instance" else (404, b"")))
        self.assertEqual(("not_typetype", None), instance.discover("tt.example", lambda u: (200, b'{"apiVersion": 2}')))
        self.assertEqual(("invalid", None), instance.discover("  ", lambda u: (200, b"")))

        def down(url):
            raise OSError("refused")

        self.assertEqual(("unreachable", None), instance.discover("tt.example", down))

    def test_device_link_is_next_to_the_api(self):
        self.assertEqual("https://tt.example/link?code=AB-12", instance.device_link("https://tt.example/api/", "AB-12"))
        self.assertEqual("http://h:8080/tt/link?code=AB", instance.device_link("http://h:8080/tt/api/", "AB"))


class DeviceLoginTest(unittest.TestCase):
    def test_polls_until_approved_and_keeps_both_tokens(self):
        store = MemoryStore()
        opener = Opener([
            ("POST", "/api/auth/device/start", Reply(200, {"deviceCode": "d", "userCode": "ABCD-EFGH", "expiresIn": 600, "interval": 2})),
            ("POST", "/api/auth/device/token", Reply(400, {"code": "authorization_pending"})),
            ("POST", "/api/auth/device/token", Reply(400, {"code": "slow_down"})),
            ("POST", "/api/auth/device/token", Reply(200, {"accessToken": "a"}, ["refresh_token=r; Path=/; HttpOnly"])),
        ])
        login = DeviceLogin(Client("https://tt.example/api/", store, opener), "Kodi")
        self.assertEqual("ABCD-EFGH", login.start())
        self.assertEqual(["pending", "slow_down", "approved"], [login.poll() for _ in range(3)])
        self.assertEqual(3, login.interval)
        self.assertEqual(("a", "r"), (store.get("access_token"), store.get("refresh_token")))

    def test_reports_refusal_and_expiry(self):
        opener = Opener([
            ("POST", "/api/auth/device/token", Reply(400, {"code": "access_denied"})),
            ("POST", "/api/auth/device/token", Reply(400, {"code": "expired_token"})),
        ])
        login = DeviceLogin(Client("https://tt.example/api/", MemoryStore(), opener), "Kodi")
        self.assertEqual(["denied", "expired"], [login.poll(), login.poll()])
