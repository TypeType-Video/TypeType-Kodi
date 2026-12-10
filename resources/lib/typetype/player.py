import urllib.parse

import xbmc
import xbmcgui
import xbmcplugin

from . import streams
from .client import ApiError
from .presence import Presence
from .ui import ADDON, client, show_error, text
from .videos import clock, history_lines

SAVE_EVERY_S = 10
PRESENCE_EVERY_S = 15
START_TIMEOUT_S = 60
RESUME_MIN_MS = 5000


def max_height():
    try:
        return int(ADDON.getSettingString("max_height") or 1080)
    except ValueError:
        return 1080


def saved_position(api, url):
    try:
        return int((api.get("progress/" + urllib.parse.quote(url, safe="")) or {}).get("position") or 0)
    except ApiError as failure:
        if failure.status == 404:
            return 0
        raise


def history_paused(api):
    try:
        return bool((api.get("settings") or {}).get("disableWatchHistory"))
    except ApiError:
        return False


def choose_start(position_ms, duration_s):
    """Offers to resume like the TV: only past the first seconds and before the last ten."""
    if position_ms < RESUME_MIN_MS or (duration_s and position_ms > duration_s * 1000 - 10000):
        return 0
    choice = xbmcgui.Dialog().contextmenu([text(30021, clock(position_ms // 1000)), text(30022)])
    if choice < 0:
        return None
    return position_ms if choice == 0 else 0


def play(handle, params):
    api = client()
    if api is None:
        xbmcplugin.setResolvedUrl(handle, False, xbmcgui.ListItem())
        return
    url = params["url"]
    signed_in = bool(api.store.get("access_token"))
    try:
        start = choose_start(saved_position(api, url), int(params.get("duration") or 0)) if signed_in else 0
        if start is None:
            xbmcplugin.setResolvedUrl(handle, False, xbmcgui.ListItem())
            return
        source = streams.resolve(api, url, max_height())
    except ApiError as failure:
        show_error(failure)
        xbmcplugin.setResolvedUrl(handle, False, xbmcgui.ListItem())
        return
    if source is None:
        show_error(ApiError(422, "no_playable_streams"))
        xbmcplugin.setResolvedUrl(handle, False, xbmcgui.ListItem())
        return
    item = xbmcgui.ListItem(params.get("title", ""), path=source.url)
    item.setMimeType(source.mime)
    item.setContentLookup(False)
    if source.mime in (streams.HLS, streams.DASH):
        item.setProperty("inputstream", "inputstream.adaptive")
        headers = "User-Agent=TypeType-Kodi%2F1"
        token = api.store.get("access_token")
        if token:
            headers += "&Authorization=" + urllib.parse.quote("Bearer " + token)
        item.setProperty("inputstream.adaptive.manifest_headers", headers)
        item.setProperty("inputstream.adaptive.stream_headers", headers)
    xbmcplugin.setResolvedUrl(handle, True, item)
    if signed_in:
        presence = Presence(api, params, source.live, ADDON.getAddonInfo("version"),
                            xbmc.getInfoLabel("System.FriendlyName")[:60])
        Tracker(api, params, start, record=not source.live and not history_paused(api), presence=presence).run()


class Tracker(xbmc.Player):
    """Follows the playback this call started and keeps the server's position and history up to date."""

    def __init__(self, api, params, start_ms, record, presence):
        super().__init__()
        self.api = api
        self.params = params
        self.start_ms = start_ms
        self.record = record
        self.presence = presence
        self.position_ms = start_ms
        self.av_started = False
        self.changed = False

    def onAVStarted(self):
        self.av_started = True

    def onPlayBackPaused(self):
        self.changed = True

    def onPlayBackResumed(self):
        self.changed = True

    def onPlayBackSeek(self, time, seekOffset):
        self.changed = True

    def onPlayBackSpeedChanged(self, speed):
        self.changed = True

    def report(self):
        paused = xbmc.getCondVisibility("Player.Paused")
        try:
            speed = float(xbmc.getInfoLabel("Player.PlaySpeed") or 1)
        except ValueError:
            speed = 1.0
        self.presence.progress(self.position_ms, paused, speed)

    def run(self):
        monitor = xbmc.Monitor()
        waited = 0
        while not self.av_started:
            if monitor.waitForAbort(0.5) or waited > START_TIMEOUT_S * 2:
                return
            waited += 1
        if self.start_ms:
            # Kodi drops a start offset on a resolved adaptive stream, so the resume point is a seek once audio and
            # video run.
            self.seekTime(self.start_ms / 1000)
        self.save(first=True)
        self.presence.start(self.start_ms)
        since = 0
        reported = 0
        while not monitor.abortRequested() and self.isPlayingVideo():
            try:
                self.position_ms = int(self.getTime() * 1000)
            except RuntimeError:
                break
            since += 1
            reported += 1
            if since >= SAVE_EVERY_S:
                since = 0
                self.save()
            if self.changed or reported >= PRESENCE_EVERY_S:
                self.changed = False
                reported = 0
                self.report()
            monitor.waitForAbort(1)
        self.save()
        self.presence.stop()

    def save(self, first=False):
        if not self.record:
            return
        url = self.params["url"]
        if first:
            self.replace_history(url)
        try:
            if first:
                self.api.call("POST", "history", body={
                    "url": url,
                    "title": self.params.get("title", ""),
                    "thumbnail": self.params.get("thumb", ""),
                    "duration": int(self.params.get("duration") or 0),
                    "channelName": self.params.get("channel", ""),
                    "channelUrl": self.params.get("channel_url", ""),
                    "channelAvatar": self.params.get("avatar", ""),
                    "progress": self.position_ms // 1000,
                })
            self.api.call("PUT", "progress", {"url": url}, {"position": self.position_ms})
        except ApiError as failure:
            xbmc.log(f"[TypeType] progress not saved: {failure.status} {failure.code}", xbmc.LOGWARNING)

    def replace_history(self, url):
        title = self.params.get("title", "")
        try:
            for line in history_lines(self.api.get("history", {"q": title, "limit": 50} if title else {"limit": 60}), url):
                self.api.call("DELETE", "history/" + line)
        except ApiError as failure:
            xbmc.log(f"[TypeType] earlier history kept: {failure.status} {failure.code}", xbmc.LOGWARNING)
