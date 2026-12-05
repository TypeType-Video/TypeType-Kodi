import xbmcgui
import xbmcplugin

from . import videos as v
from .ui import client, finish, folder, guarded, link, text, video_item

PAGE = 24
HISTORY_PAGE = 60


def root(handle, params):
    api = client()
    signed_in = api is not None and bool(api.store.get("access_token"))
    if signed_in:
        folder(handle, text(30010), link("feed"))
    folder(handle, text(30011), link("home", service=0))
    if signed_in:
        folder(handle, text(30012), link("history"))
        folder(handle, text(30013), link("watch_later"))
        folder(handle, text(30014), link("favorites"))
        folder(handle, text(30015), link("playlists"))
    folder(handle, text(30016), link("search", service=0), "DefaultAddonsSearch.png")
    folder(handle, text(30017), link("services"))
    if not signed_in:
        item = xbmcgui.ListItem(text(30002))
        xbmcplugin.addDirectoryItem(handle, link("signin"), item, isFolder=False)
    finish(handle, content="")


def need_client(handle):
    api = client()
    if api is None:
        xbmcgui.Dialog().notification("TypeType", text(30034))
        xbmcplugin.endOfDirectory(handle, succeeded=False)
    return api


def listing(handle, items, next_url=None):
    api = client()
    for item in v.videos(items):
        video_item(handle, api, item)
    if next_url:
        folder(handle, text(30018), next_url, "DefaultFolderBack.png")
    finish(handle)


def feed(handle, params):
    api = need_client(handle)
    if api is None:
        return

    def work():
        page = api.get("subscriptions/feed", {"limit": PAGE, "cursor": params.get("cursor")}) or {}
        cursor = page.get("nextpage")
        listing(handle, page.get("videos"), link("feed", cursor=cursor) if cursor else None)

    guarded(handle, work)


def home(handle, params):
    api = need_client(handle)
    if api is None:
        return
    service = params.get("service", "0")

    def work():
        page = api.get("recommendations/home", {"service": service, "limit": PAGE, "cursor": params.get("cursor")}) or {}
        items = page.get("items") or []
        if not items and not params.get("cursor"):
            items = api.get("trending", {"service": service}) or []
            listing(handle, items)
            return
        cursor = page.get("nextCursor") if page.get("hasMore") else None
        listing(handle, items, link("home", service=service, cursor=cursor) if cursor else None)

    guarded(handle, work)


def history(handle, params):
    api = need_client(handle)
    if api is None:
        return
    offset = int(params.get("offset", "0"))

    def work():
        items = api.get("history", {"limit": HISTORY_PAGE, "offset": offset}) or []
        more = len(items) >= HISTORY_PAGE
        listing(handle, items, link("history", offset=offset + HISTORY_PAGE) if more else None)

    guarded(handle, work)


def library(path):
    def show(handle, params):
        api = need_client(handle)
        if api is not None:
            guarded(handle, lambda: listing(handle, api.get(path) or []))

    return show


def playlists(handle, params):
    api = need_client(handle)
    if api is None:
        return

    def work():
        for playlist in api.get("playlists") or []:
            folder(handle, f'{playlist.get("name", "")} ({playlist.get("videoCount", 0)})',
                   link("playlist", id=playlist.get("id")), "DefaultPlaylist.png")
        finish(handle, content="")

    guarded(handle, work)


def playlist(handle, params):
    api = need_client(handle)
    if api is not None:
        guarded(handle, lambda: listing(handle, (api.get("playlists/" + params["id"]) or {}).get("videos")))


def services(handle, params):
    api = need_client(handle)
    if api is None:
        return

    def work():
        for service in api.get("services") or []:
            if not service.get("available", True):
                continue
            folder(handle, service.get("name", ""), link("service", id=service.get("id"), name=service.get("name")))
        finish(handle, content="")

    guarded(handle, work)


def service(handle, params):
    folder(handle, text(30011), link("home", service=params["id"]))
    folder(handle, text(30020, params.get("name", "")), link("search", service=params["id"]), "DefaultAddonsSearch.png")
    finish(handle, content="")


def search(handle, params):
    api = need_client(handle)
    if api is None:
        return
    query = params.get("q")
    if not query:
        query = xbmcgui.Dialog().input(text(30016))
        if not query:
            xbmcplugin.endOfDirectory(handle, succeeded=False)
            return
    service_id = params.get("service", "0")

    def work():
        page = api.get("search", {"q": query, "service": service_id, "nextpage": params.get("page")}) or {}
        for channel in page.get("channels") or []:
            if channel.get("url"):
                folder(handle, channel.get("name", ""), link("channel", url=channel["url"]),
                       api.absolute(channel.get("thumbnailUrl") or channel.get("avatarUrl") or "") or "DefaultArtist.png")
        nxt = page.get("nextpage")
        listing(handle, page.get("items"), link("search", service=service_id, q=query, page=nxt) if nxt else None)

    guarded(handle, work)


def channel(handle, params):
    api = need_client(handle)
    if api is None:
        return

    def work():
        page = api.call("POST", "channel/page", body={"url": params["url"], "nextpage": params.get("page")}) or {}
        nxt = page.get("nextpage")
        listing(handle, page.get("videos"), link("channel", url=params["url"], page=nxt) if nxt else None)

    guarded(handle, work)
