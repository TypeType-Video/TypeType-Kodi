import urllib.parse

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin
import xbmcvfs

from . import errors
from .client import ApiError, Client
from .store import FileStore

ADDON = xbmcaddon.Addon()
BASE = "plugin://plugin.video.typetype/"


def text(string_id, *args):
    value = ADDON.getLocalizedString(string_id)
    return value.format(*args) if args else value


def link(action, **params):
    params = {k: v for k, v in params.items() if v not in (None, "")}
    return BASE + "?" + urllib.parse.urlencode(dict(action=action, **params))


def store():
    return FileStore(xbmcvfs.translatePath(ADDON.getAddonInfo("profile")) + "session.json")


def client(session=None):
    session = session or store()
    base = session.get("api_base")
    return Client(base, session) if base else None


def show_error(error):
    string_id, args = errors.describe(error)
    xbmc.log(f"[TypeType] {error.status} {error.code} {error.request_id} {error}", xbmc.LOGWARNING)
    youtube_url = getattr(error, "youtube_url", "")
    if youtube_url and string_id in errors.YOUTUBE_BLOCKS.values():
        xbmcgui.Dialog().ok("TypeType", text(string_id) + "\n\n" + text(errors.WATCH_ON_YOUTUBE, youtube_url))
        return
    xbmcgui.Dialog().notification("TypeType", text(string_id, *args), xbmcgui.NOTIFICATION_WARNING, 6000)


def folder(handle, label, url, icon="DefaultFolder.png"):
    item = xbmcgui.ListItem(label)
    item.setArt({"icon": icon, "thumb": icon})
    xbmcplugin.addDirectoryItem(handle, url, item, isFolder=True)


def video_item(handle, api, video):
    item = xbmcgui.ListItem(video["title"])
    thumb = api.absolute(video["thumbnail"])
    item.setArt({"thumb": thumb, "icon": thumb, "poster": thumb})
    tag = item.getVideoInfoTag()
    tag.setTitle(video["title"])
    tag.setMediaType("video")
    tag.setPlot(video["description"])
    if video["duration"] > 0:
        tag.setDuration(video["duration"])
    # The add-on asks where to start from the server's position; an empty resume point keeps Kodi from also offering
    # the bookmark it saved itself, which would be a second menu.
    tag.setResumePoint(0, max(video["duration"], 1))
    if video["channel"]:
        tag.setStudios([video["channel"]])
    item.setProperty("IsPlayable", "true")
    menu = []
    if video["channel_url"]:
        menu.append((text(30019), "Container.Update(" + link("channel", url=video["channel_url"]) + ")"))
    item.addContextMenuItems(menu)
    url = link("play", url=video["url"], title=video["title"], thumb=video["thumbnail"], duration=video["duration"],
               channel=video["channel"], channel_url=video["channel_url"], avatar=video["channel_avatar"])
    xbmcplugin.addDirectoryItem(handle, url, item, isFolder=False)


def finish(handle, content="videos", ok=True):
    if content:
        xbmcplugin.setContent(handle, content)
    xbmcplugin.endOfDirectory(handle, succeeded=ok, cacheToDisc=False)


def guarded(handle, work):
    """Runs one listing; a failed call shows its message and ends the listing instead of an empty folder."""
    try:
        work()
    except ApiError as failure:
        show_error(failure)
        xbmcplugin.endOfDirectory(handle, succeeded=False)
