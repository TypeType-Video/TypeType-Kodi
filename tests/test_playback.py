import unittest

from tests.fakes import MemoryStore, Opener, Reply
from typetype import errors, streams, videos
from typetype.client import ApiError, Client, parse_error

BASE = "https://tt.example/api/"


class StreamsTest(unittest.TestCase):
    def test_youtube_plays_the_whole_sabr_manifest(self):
        formats = {"videoOnlyStreams": [{"itag": 299, "height": 1080, "codec": "avc1.64002A"}],
                   "audioStreams": [{"itag": 140, "codec": "mp4a.40.2"}]}
        api = Client(BASE, MemoryStore(), Opener([("GET", "/api/streams/youtube/sabr", Reply(200, formats))]))
        source = streams.resolve(api, "https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        self.assertEqual((BASE + "sabr/manifest/dQw4w9WgXcQ?videoItag=299&audioItag=140", streams.DASH), (source.url, source.mime))

    def test_youtube_formats_stay_under_the_cap_and_prefer_h264(self):
        stream = {"videoOnlyStreams": [{"itag": 315, "height": 2160, "codec": "vp9"},
                                       {"itag": 399, "height": 1080, "codec": "av01.0.09M.08"},
                                       {"itag": 303, "height": 1080, "codec": "vp9"},
                                       {"itag": 299, "height": 1080, "codec": "avc1.64002A"},
                                       {"itag": 247, "height": 720, "codec": "vp9"}],
                  "audioStreams": [{"itag": 251, "codec": "opus"}, {"itag": 140, "codec": "mp4a.40.2"}]}
        self.assertEqual((299, 140), streams.youtube_formats(stream, 1080))
        self.assertEqual((247, 140), streams.youtube_formats(stream, 720))
        self.assertEqual((None, None), streams.youtube_formats({}, 1080))

    def test_a_running_live_plays_its_playlist(self):
        for service, url in (("youtube/sabr", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
                             ("bilibili", "https://live.bilibili.com/1")):
            opener = Opener([("GET", "/api/streams/" + service, Reply(200, {"isLive": True, "hlsUrl": "/streams/live.m3u8"}))])
            source = streams.resolve(Client(BASE, MemoryStore(), opener), url)
            self.assertEqual((BASE + "streams/live.m3u8", streams.HLS, True), (source.url, source.mime, source.live))

    def test_providers_play_one_server_manifest(self):
        opener = Opener([("GET", "/api/streams/niconico", Reply(200, {"isLive": False})),
                         ("GET", "/api/streams/bilibili", Reply(200, {"isLive": False}))])
        api = Client(BASE, MemoryStore(), opener)
        nico = streams.resolve(api, "https://www.nicovideo.jp/watch/sm9")
        self.assertEqual((BASE + "streams/manifest?url=https%3A%2F%2Fwww.nicovideo.jp%2Fwatch%2Fsm9&format=hls", streams.HLS),
                         (nico.url, nico.mime))
        bili = streams.resolve(api, "https://www.bilibili.com/video/BV1xx411c7mD")
        self.assertEqual(streams.DASH, bili.mime)

    def test_plugins_play_their_signed_link(self):
        opener = Opener([("GET", "/api/streams/plugin", Reply(200, {"hlsUrl": "/plugins/media/pm1.t/master.m3u8"}))])
        source = streams.resolve(Client(BASE, MemoryStore(), opener), "https://framatube.org/w/abc")
        self.assertEqual((BASE + "plugins/media/pm1.t/master.m3u8", streams.HLS), (source.url, source.mime))

    def test_a_plugin_without_hls_plays_its_largest_muxed_file(self):
        stream = {"videoStreams": [{"url": "/plugins/media/pm1.t/360.mp4", "height": 360},
                                   {"url": "/plugins/media/pm1.t/720.mp4", "height": 720},
                                   {"url": "/plugins/media/pm1.t/1080.mp4", "height": 1080, "isVideoOnly": True}]}
        source = streams.from_stream(Client(BASE, MemoryStore()), stream)
        self.assertEqual(BASE + "plugins/media/pm1.t/720.mp4", source.url)
        self.assertIsNone(streams.from_stream(Client(BASE, MemoryStore()), {}))


class ErrorsTest(unittest.TestCase):
    def test_plugin_failures_name_the_plugin(self):
        self.assertEqual((30055, ["PeerTube"]), errors.describe(ApiError(503, "upstream_unavailable", plugin="PeerTube")))
        self.assertEqual((30051, ["PeerTube"]), errors.describe(ApiError(502, "plugin_invalid_output", plugin="PeerTube")))

    def test_videos_youtube_blocks_say_why_and_keep_their_youtube_page(self):
        body = b'{"code":"age_restricted","youtubeUrl":"https://www.youtube.com/watch?v=abc"}'
        error = parse_error(403, body)
        self.assertEqual("https://www.youtube.com/watch?v=abc", error.youtube_url)
        self.assertEqual((30060, []), errors.describe(error))
        foreign = parse_error(404, b'{"code":"content_unavailable","youtubeUrl":"https://example.com/watch?v=abc"}')
        self.assertEqual("", foreign.youtube_url)
        self.assertEqual((errors.SERVER, []), errors.describe(foreign))

    def test_other_failures(self):
        self.assertEqual((errors.UNREACHABLE, []), errors.describe(ApiError(0, "network")))
        self.assertEqual((errors.SIGN_IN, []), errors.describe(ApiError(401)))
        self.assertEqual((errors.SERVER, []), errors.describe(ApiError(503, "upstream_unavailable")))


class VideosTest(unittest.TestCase):
    def test_reads_feed_and_library_shapes(self):
        feed = videos.video({"url": "u", "title": "t", "thumbnailUrl": "th", "duration": 61, "uploaderName": "c"})
        library = videos.video({"videoUrl": "u", "title": "t", "thumbnail": "th", "channelName": "c", "duration": 61})
        self.assertEqual(feed["url"], library["url"])
        self.assertEqual((feed["thumbnail"], feed["channel"]), (library["thumbnail"], library["channel"]))
        self.assertEqual([], videos.videos([{"type": "channel", "url": "c"}, {"title": "no url"}]))

    def test_clock(self):
        self.assertEqual(("0:05", "1:01", "1:00:00"), (videos.clock(5), videos.clock(61), videos.clock(3600)))


class HistoryLinesTest(unittest.TestCase):
    def test_only_the_lines_of_that_video_are_replaced(self):
        entries = [{"id": "a", "url": "https://youtu.be/x"}, {"id": "b", "url": "https://youtu.be/y"},
                   {"id": "c", "url": "https://youtu.be/x"}, {"url": "https://youtu.be/x"}, "bad"]
        self.assertEqual(["a", "c"], videos.history_lines(entries, "https://youtu.be/x"))
        self.assertEqual([], videos.history_lines(None, "https://youtu.be/x"))
