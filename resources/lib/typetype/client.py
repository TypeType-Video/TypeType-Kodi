import json
import urllib.error
import urllib.parse
import urllib.request
from http.cookies import SimpleCookie

REFRESH_COOKIE = "refresh_token"
USER_AGENT = "TypeType-Kodi/1"


YOUTUBE_WATCH = "https://www.youtube.com/watch?v="


class ApiError(Exception):
    """A failed call: the HTTP status, the server's error code, and the plugin that answered, if any."""

    def __init__(self, status, code="", message="", plugin="", request_id="", youtube_url=""):
        super().__init__(message or code or str(status))
        self.status = status
        self.code = code
        self.plugin = plugin
        self.request_id = request_id
        self.youtube_url = youtube_url


def parse_error(status, body):
    try:
        data = json.loads(body or b"{}")
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    plugin = data.get("plugin") if isinstance(data.get("plugin"), dict) else {}
    code = data.get("code") or (data.get("error") if isinstance(data.get("error"), str) else "") or ""
    youtube_url = data.get("youtubeUrl") if isinstance(data.get("youtubeUrl"), str) else ""
    return ApiError(status, code, str(data.get("message") or data.get("error") or ""), plugin.get("name") or "",
                    data.get("requestId") or "", youtube_url if youtube_url.startswith(YOUTUBE_WATCH) else "")


def refresh_cookie(headers):
    cookie = SimpleCookie()
    for value in headers.get_all("Set-Cookie") or []:
        try:
            cookie.load(value)
        except Exception:
            continue
    morsel = cookie.get(REFRESH_COOKIE)
    return morsel.value if morsel is not None else None


class Client:
    """Calls one TypeType server. Tokens live in store; an expired access token is renewed once with the refresh
    token, which the server sends as a cookie and rotates on every renewal."""

    def __init__(self, api_base, store, opener=None, timeout=20):
        self.api_base = api_base if api_base.endswith("/") else api_base + "/"
        self.store = store
        self.opener = opener or urllib.request.build_opener()
        self.timeout = timeout

    def url(self, path, query=None):
        target = self.api_base + path.lstrip("/")
        params = {k: v for k, v in (query or {}).items() if v is not None and v != ""}
        return target + ("?" + urllib.parse.urlencode(params) if params else "")

    def get(self, path, query=None):
        return self.call("GET", path, query)

    def call(self, method, path, query=None, body=None, auth=True):
        try:
            return self._send(method, path, query, body, auth)
        except ApiError as failure:
            if failure.status != 401 or not auth or not self.refresh():
                raise
            return self._send(method, path, query, body, auth)

    def logout(self):
        """Ends the session on the server: it reads the refresh token from its cookie."""
        token = self.store.get("refresh_token")
        self.raw("POST", "auth/logout", cookie=REFRESH_COOKIE + "=" + token if token else None)

    def raw(self, method, path, query=None, body=None, auth=True, cookie=None):
        """Sends one request and returns (status, headers, body) for any status, without renewing the token."""
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.url(path, query), data=data, method=method)
        request.add_header("User-Agent", USER_AGENT)
        request.add_header("Accept", "application/json")
        if data is not None:
            request.add_header("Content-Type", "application/json")
        token = self.store.get("access_token") if auth else None
        if token:
            request.add_header("Authorization", "Bearer " + token)
        if cookie:
            request.add_header("Cookie", cookie)
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                return response.status, response.headers, response.read()
        except urllib.error.HTTPError as failure:
            return failure.code, failure.headers, failure.read()
        except (urllib.error.URLError, OSError) as failure:
            late = isinstance(getattr(failure, "reason", failure), TimeoutError)
            raise ApiError(0, "timeout" if late else "network", str(failure)) from failure

    def _send(self, method, path, query, body, auth):
        status, headers, payload = self.raw(method, path, query, body, auth)
        if status >= 400:
            raise parse_error(status, payload)
        self.keep_refresh(headers)
        if not payload:
            return None
        try:
            return json.loads(payload)
        except ValueError:
            return None

    def keep_refresh(self, headers):
        token = refresh_cookie(headers)
        if token:
            self.store.set("refresh_token", token)

    def refresh(self):
        token = self.store.get("refresh_token")
        if not token:
            return False
        status, headers, payload = self.raw("POST", "auth/refresh", body={"token": token}, auth=False)
        if status != 200:
            if status in (401, 403):
                self.store.clear()
            return False
        self.keep_refresh(headers)
        try:
            access = json.loads(payload).get("accessToken")
        except (ValueError, AttributeError):
            return False
        if not access:
            return False
        self.store.set("access_token", access)
        return True

    def absolute(self, link):
        """Server paths such as /plugins/media/... are relative to the API base, like the TV and web resolve them."""
        if not link or "://" in link:
            return link or ""
        return self.api_base + link.lstrip("/")
