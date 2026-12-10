import uuid

from .client import ApiError

CLIENT_NAME = "TypeType Kodi"
DEVICE_TYPE = "kodi"


def device_id(store):
    """One id per Kodi install, kept across sign-outs so the server sees the same device."""
    known = store.get("device_id")
    if known:
        return known
    made = str(uuid.uuid4())
    store.set("device_id", made)
    return made


class Presence:
    """Tells the server what plays, as the other clients do: it shows it in active sessions and hands it to the
    plugins a user turned on. A live has no duration, which the server reads as a live."""

    def __init__(self, api, params, live, version, device_name):
        self.api = api
        self.params = params
        self.live = live
        self.device = {
            "clientName": CLIENT_NAME,
            "clientVersion": version,
            "deviceId": device_id(api.store),
            "deviceName": device_name or "Kodi",
            "deviceType": DEVICE_TYPE,
        }
        self.started = False

    def payload(self, position_ms, paused, speed):
        duration_s = 0 if self.live else int(self.params.get("duration") or 0)
        body = dict(self.device)
        body.update({
            "videoUrl": self.params["url"],
            "title": self.params.get("title", ""),
            "thumbnail": self.params.get("thumb") or None,
            "channelName": self.params.get("channel") or None,
            "channelUrl": self.params.get("channel_url") or None,
            "positionMs": max(0, int(position_ms)),
            "durationMs": duration_s * 1000 if duration_s > 0 else None,
            "isLive": self.live,
            "playbackSpeed": speed,
            "paused": paused,
        })
        return body

    def start(self, position_ms, paused=False, speed=1.0):
        self.started = self._send("sessions/playback/start", self.payload(position_ms, paused, speed))

    def progress(self, position_ms, paused, speed=1.0):
        if self.started:
            self._send("sessions/playback/progress", self.payload(position_ms, paused, speed))

    def stop(self):
        if self.started:
            self.started = False
            self._send("sessions/playback/stop", dict(self.device))

    def _send(self, path, body):
        try:
            self.api.call("POST", path, body=body)
            return True
        except ApiError:
            return False
