import json

PENDING = ("authorization_pending", "authorization_scanned")


class DeviceLogin:
    """The device-code sign-in: start once, then poll until the code is approved, refused or expired."""

    def __init__(self, client, device_name):
        self.client = client
        self.device_name = device_name
        self.device_code = ""
        self.user_code = ""
        self.interval = 2
        self.expires_in = 600

    def start(self):
        reply = self.client.call("POST", "auth/device/start", body={"deviceName": self.device_name}, auth=False) or {}
        self.device_code = reply.get("deviceCode", "")
        self.user_code = reply.get("userCode", "")
        self.interval = max(int(reply.get("interval") or 2), 1)
        self.expires_in = int(reply.get("expiresIn") or 600)
        return self.user_code

    def poll(self):
        """One poll: "approved" (tokens stored), "pending", "slow_down", "expired", "denied" or "disabled"."""
        status, headers, payload = self.client.raw("POST", "auth/device/token", body={"deviceCode": self.device_code},
                                                   auth=False)
        try:
            reply = json.loads(payload or b"{}")
        except ValueError:
            reply = {}
        if status == 200 and reply.get("accessToken"):
            self.client.store.set("access_token", reply["accessToken"])
            self.client.keep_refresh(headers)
            return "approved"
        code = reply.get("code", "")
        if code in PENDING or status >= 500:
            return "pending"
        if code == "slow_down":
            self.interval += 1
            return "slow_down"
        if code == "device_login_disabled":
            return "disabled"
        if code == "access_denied":
            return "denied"
        return "expired"
