import json
import unittest

from tests.fakes import MemoryStore, Opener, Reply
from typetype.client import Client
from typetype.presence import Presence

BASE = "https://tt.example/api/"
PARAMS = {"url": "https://www.youtube.com/watch?v=abc", "title": "A video", "duration": "90",
          "channel": "Someone", "channel_url": "https://www.youtube.com/channel/c"}


def sent(opener, index):
    return json.loads(opener.sent[index].data)


class PresenceTest(unittest.TestCase):
    def presence(self, replies, live=False, params=PARAMS):
        opener = Opener(replies)
        api = Client(BASE, MemoryStore(access_token="t"), opener)
        return Presence(api, params, live, "1.2.0", "Living room"), opener, api

    def test_a_video_is_started_progressed_and_stopped(self):
        presence, opener, _ = self.presence([("POST", "/api/sessions/playback/start", Reply(204)),
                                             ("POST", "/api/sessions/playback/progress", Reply(204)),
                                             ("POST", "/api/sessions/playback/stop", Reply(204))])
        presence.start(1000)
        presence.progress(16000, True, 1.5)
        presence.stop()
        presence.stop()
        start, progress, stop = sent(opener, 0), sent(opener, 1), sent(opener, 2)
        self.assertEqual((90000, False, "https://www.youtube.com/channel/c"),
                         (start["durationMs"], start["isLive"], start["channelUrl"]))
        self.assertEqual((16000, True, 1.5), (progress["positionMs"], progress["paused"], progress["playbackSpeed"]))
        self.assertEqual(("TypeType Kodi", "kodi", "Living room"), (stop["clientName"], stop["deviceType"], stop["deviceName"]))
        self.assertNotIn("videoUrl", stop)
        self.assertEqual(3, len(opener.sent))

    def test_a_live_has_no_duration(self):
        presence, opener, _ = self.presence([("POST", "/api/sessions/playback/start", Reply(204))], live=True,
                                            params=dict(PARAMS, duration="0"))
        presence.start(0)
        body = sent(opener, 0)
        self.assertTrue(body["isLive"])
        self.assertIsNone(body["durationMs"])

    def test_a_refused_start_sends_nothing_more(self):
        presence, opener, _ = self.presence([("POST", "/api/sessions/playback/start", Reply(403, {"error": "no"}))])
        presence.start(0)
        presence.progress(5000, False)
        presence.stop()
        self.assertEqual(1, len(opener.sent))

    def test_the_device_id_survives_a_sign_out(self):
        presence, _, api = self.presence([])
        first = presence.device["deviceId"]
        api.store.clear()
        self.assertEqual(first, Presence(api, PARAMS, False, "1.2.0", "").device["deviceId"])
        self.assertEqual("Kodi", Presence(api, PARAMS, False, "1.2.0", "").device["deviceName"])
