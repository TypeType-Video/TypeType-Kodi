import sys
import urllib.parse

import xbmcplugin

from resources.lib.typetype import player, routes, session

ROUTES = {
    "": routes.root,
    "feed": routes.feed,
    "home": routes.home,
    "history": routes.history,
    "watch_later": routes.library("watch-later"),
    "favorites": routes.library("favorites"),
    "playlists": routes.playlists,
    "playlist": routes.playlist,
    "services": routes.services,
    "service": routes.service,
    "search": routes.search,
    "channel": routes.channel,
    "play": player.play,
}


def run(argv):
    handle = int(argv[1]) if len(argv) > 1 and argv[1].lstrip("-").isdigit() else -1
    params = dict(urllib.parse.parse_qsl(argv[2].lstrip("?") if len(argv) > 2 else ""))
    action = params.pop("action", "")
    if action in ("signin", "signout"):
        # Kodi may open these as a folder; ending it first keeps a later refresh from running them again.
        if handle >= 0:
            xbmcplugin.endOfDirectory(handle, succeeded=False)
        if action == "signin":
            session.sign_in()
        else:
            session.sign_out()
    elif action in ROUTES:
        ROUTES[action](handle, params)


if __name__ == "__main__":
    run(sys.argv)
