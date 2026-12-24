import io
import json
import urllib.error
from email.message import Message


class MemoryStore:
    def __init__(self, **data):
        self.data = dict(data)

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value):
        self.data[key] = value

    def clear(self):
        self.data = {k: v for k, v in self.data.items() if k in ("api_base", "address", "device_id")}


class Reply:
    def __init__(self, status, body=None, cookies=()):
        self.status = status
        self.body = b"" if body is None else json.dumps(body).encode()
        self.headers = Message()
        for cookie in cookies:
            self.headers["Set-Cookie"] = cookie

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class Opener:
    """Answers requests from a list of (method, path, Reply) in order and records what was sent."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.sent = []

    def open(self, request, timeout=None):
        self.sent.append(request)
        method, path, reply = self.replies.pop(0)
        assert request.get_method() == method, (request.get_method(), method)
        assert path in request.full_url, (request.full_url, path)
        if reply.status >= 400:
            raise urllib.error.HTTPError(request.full_url, reply.status, "", reply.headers, io.BytesIO(reply.body))
        return reply
