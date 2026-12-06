def video(raw):
    """One video from any list the server returns (feeds, search, history, playlists), as the fields Kodi shows."""
    return {
        "url": raw.get("url") or raw.get("videoUrl") or raw.get("id") or "",
        "title": raw.get("title") or "",
        "thumbnail": raw.get("thumbnailUrl") or raw.get("thumbnail") or "",
        "duration": int(raw.get("duration") or 0),
        "channel": raw.get("uploaderName") or raw.get("channelName") or "",
        "channel_url": raw.get("uploaderUrl") or raw.get("channelUrl") or "",
        "channel_avatar": raw.get("uploaderAvatarUrl") or raw.get("channelAvatar") or "",
        "description": raw.get("shortDescription") or raw.get("description") or "",
        "live": bool(raw.get("isLive")),
        "position": int(raw.get("progress") or raw.get("watchPosition") or 0),
    }


def videos(items):
    out = []
    for raw in items or []:
        if not isinstance(raw, dict) or raw.get("type") in ("channel", "playlist"):
            continue
        item = video(raw)
        if item["url"]:
            out.append(item)
    return out


def history_lines(entries, url):
    """The ids of the history lines of one video: the server keeps every line it is sent, so a new watch replaces
    them, as the web does."""
    return [e["id"] for e in entries or [] if isinstance(e, dict) and e.get("url") == url and e.get("id")]


def clock(seconds):
    seconds = max(int(seconds), 0)
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"
