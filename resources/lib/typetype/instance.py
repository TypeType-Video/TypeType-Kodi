import json
import urllib.parse

SUPPORTED_API_VERSION = 1


def normalize(address):
    """The origin of what the user typed: https unless a scheme is given, path and query dropped."""
    text = (address or "").strip().rstrip("/")
    if not text:
        return None
    if "://" not in text:
        text = "https://" + text
    parts = urllib.parse.urlsplit(text)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, "/", "", ""))


def candidates(origin):
    return [origin + "api/", origin]


def discover(address, fetch):
    """Finds the API base of a TypeType server. fetch(url) returns (status, body) or raises OSError.
    Returns ("ok", api_base), ("invalid", None), ("unreachable", None) or ("not_typetype", None)."""
    origin = normalize(address)
    if origin is None:
        return "invalid", None
    for base in candidates(origin):
        try:
            status, body = fetch(base + "instance")
        except OSError:
            return "unreachable", None
        if status != 200:
            continue
        try:
            info = json.loads(body)
        except ValueError:
            continue
        if isinstance(info, dict) and info.get("apiVersion") == SUPPORTED_API_VERSION:
            return "ok", base
    return "not_typetype", None


def device_link(api_base, user_code):
    """The web page that approves a device: the instance's /link page, next to its /api base."""
    parts = urllib.parse.urlsplit(api_base)
    segments = [s for s in parts.path.split("/") if s]
    if segments and segments[-1] == "api":
        segments.pop()
    path = "/" + "/".join(segments + ["link"])
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, urllib.parse.urlencode({"code": user_code}), ""))
