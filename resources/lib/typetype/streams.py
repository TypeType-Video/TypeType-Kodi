import re
import urllib.parse

YOUTUBE_ID = re.compile(r"(?:[?&]v=|/shorts/|/live/|youtu\.be/)([A-Za-z0-9_-]{6,})")
HLS = "application/vnd.apple.mpegurl"
DASH = "application/dash+xml"


def service_of(url):
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    if host == "youtu.be" or host == "youtube.com" or host.endswith(".youtube.com"):
        return "youtube"
    if host.endswith("bilibili.com") or host == "b23.tv":
        return "bilibili"
    if host.endswith("nicovideo.jp") or host == "nico.ms":
        return "niconico"
    return "plugin"


class Source:
    def __init__(self, url, mime, live=False):
        self.url = url
        self.mime = mime
        self.live = live


def youtube_id(url):
    match = YOUTUBE_ID.search(url)
    return match.group(1) if match else None


CODEC_ORDER = ("avc1", "vp9", "vp09", "av01")


def youtube_formats(stream, max_height):
    """The video and audio itags to ask SABR for: the tallest video under the cap, H.264 first at equal height for
    the decoders of small boxes, and AAC audio when the video offers it."""
    def rank(s):
        codec = (s.get("codec") or "").lower()
        order = next((i for i, c in enumerate(CODEC_ORDER) if codec.startswith(c)), len(CODEC_ORDER))
        return (s.get("height") or 0, -order, -(s.get("fps") or 0))

    videos = [s for s in stream.get("videoOnlyStreams") or [] if s.get("itag") and 0 < (s.get("height") or 0) <= max_height]
    video = max(videos, key=rank)["itag"] if videos else None
    audios = stream.get("audioStreams") or []
    audio = next((s["itag"] for s in audios if (s.get("codec") or "").startswith("mp4a") and s.get("itag")), None)
    return video, audio


def live_source(client, stream):
    """The playlist of a running live: the server builds no manifest for it, as it has no end yet."""
    if stream.get("isLive") and stream.get("hlsUrl"):
        return Source(client.absolute(stream["hlsUrl"]), HLS, live=True)
    return None


def resolve(client, url, max_height=1080):
    """What Kodi plays: one address per video. YouTube plays its SABR session as one static manifest, BiliBili the
    server's MPD over its direct streams, NicoNico the server's HLS master over its separate playlists, and plugins
    their signed link."""
    kind = service_of(url)
    if kind == "youtube":
        video_id = youtube_id(url)
        if video_id is None:
            return None
        stream = client.get("streams/youtube/sabr", {"url": url}) or {}
        live = live_source(client, stream)
        if live is not None:
            return live
        video, audio = youtube_formats(stream, max_height)
        return Source(client.url("sabr/manifest/" + video_id, {"videoItag": video, "audioItag": audio}), DASH)
    if kind in ("bilibili", "niconico"):
        stream = client.get("streams/" + kind, {"url": url}) or {}
        live = live_source(client, stream)
        if live is not None:
            return live
        if kind == "niconico":
            return Source(client.url("streams/manifest", {"url": url, "format": "hls"}), HLS)
        return Source(client.url("streams/manifest", {"url": url}), DASH)
    stream = client.get("streams/plugin", {"url": url}) or {}
    return from_stream(client, stream)


def from_stream(client, stream):
    if stream.get("hlsUrl"):
        return Source(client.absolute(stream["hlsUrl"]), HLS, live=bool(stream.get("isLive")))
    if stream.get("dashMpdUrl"):
        return Source(client.absolute(stream["dashMpdUrl"]), DASH)
    muxed = [s for s in stream.get("videoStreams") or [] if not s.get("isVideoOnly") and s.get("url")]
    if not muxed:
        return None
    best = max(muxed, key=lambda s: s.get("height") or 0)
    return Source(client.absolute(best["url"]), best.get("mimeType") or "video/mp4")
