import json
import unittest

from tests.fakes import MemoryStore, Opener, Reply
from typetype.client import ApiError, Client

BASE = "https://tt.example/api/"


class ClientTest(unittest.TestCase):
    def test_renews_an_expired_token_once_and_keeps_the_rotated_refresh_token(self):
        store = MemoryStore(access_token="old", refresh_token="r1")
        opener = Opener([
            ("GET", "/api/history", Reply(401, {"error": "Invalid token"})),
            ("POST", "/api/auth/refresh", Reply(200, {"accessToken": "new"}, ["refresh_token=r2; Path=/api/auth; HttpOnly"])),
            ("GET", "/api/history", Reply(200, [{"url": "u"}])),
        ])
        result = Client(BASE, store, opener).get("history")
        self.assertEqual([{"url": "u"}], result)
        self.assertEqual("new", store.get("access_token"))
        self.assertEqual("r2", store.get("refresh_token"))
        self.assertEqual({"token": "r1"}, json.loads(opener.sent[1].data))
        self.assertEqual("Bearer new", opener.sent[2].get_header("Authorization"))

    def test_a_refused_refresh_signs_out(self):
        store = MemoryStore(api_base=BASE, access_token="old", refresh_token="r1")
        opener = Opener([
            ("GET", "/api/feed", Reply(401)),
            ("POST", "/api/auth/refresh", Reply(401)),
        ])
        with self.assertRaises(ApiError) as caught:
            Client(BASE, store, opener).get("feed")
        self.assertEqual(401, caught.exception.status)
        self.assertEqual({"api_base": BASE}, store.data)

    def test_reads_the_plugin_from_an_error(self):
        body = {"code": "upstream_unavailable", "error": "upstream_unavailable", "requestId": "r",
                "plugin": {"id": "video.typetype.peertube", "name": "PeerTube", "version": "1.0.0"}}
        opener = Opener([("GET", "/api/search", Reply(503, body))])
        with self.assertRaises(ApiError) as caught:
            Client(BASE, MemoryStore(), opener).get("search", {"q": "x", "service": 1001})
        self.assertEqual(("upstream_unavailable", "PeerTube", "r"),
                         (caught.exception.code, caught.exception.plugin, caught.exception.request_id))

    def test_drops_empty_query_values_and_resolves_server_paths(self):
        api = Client("https://tt.example/api", MemoryStore())
        self.assertEqual(BASE + "feed?limit=24", api.url("feed", {"limit": 24, "cursor": None}))
        self.assertEqual(BASE + "plugins/media/pm1.x/a.jpg", api.absolute("/plugins/media/pm1.x/a.jpg"))
        self.assertEqual("https://cdn.example/a.jpg", api.absolute("https://cdn.example/a.jpg"))

    def test_logout_sends_the_refresh_cookie(self):
        opener = Opener([("POST", "/api/auth/logout", Reply(200, {"ok": True}))])
        Client(BASE, MemoryStore(access_token="a", refresh_token="r1"), opener).logout()
        self.assertEqual("refresh_token=r1", opener.sent[0].get_header("Cookie"))
