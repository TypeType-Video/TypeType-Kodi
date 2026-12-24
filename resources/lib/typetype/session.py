import time
import urllib.error
import urllib.request

import xbmc
import xbmcgui

from . import errors, instance
from .client import USER_AGENT, ApiError, Client
from .device_login import DeviceLogin
from .ui import ADDON, store, text


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as failure:
        return failure.code, failure.read()


def configure():
    """Finds the API base of the address in the settings, once per address."""
    address = ADDON.getSettingString("server")
    session = store()
    if not address.strip():
        xbmcgui.Dialog().ok("TypeType", text(30034))
        return None
    if session.get("address") == address and session.get("api_base"):
        return session
    outcome, base = instance.discover(address, fetch)
    if outcome != "ok":
        xbmcgui.Dialog().ok("TypeType", text(30036 if outcome == "unreachable" else 30037))
        return None
    session.data = {"address": address, "api_base": base}
    session.set("api_base", base)
    return session


def sign_in():
    session = configure()
    if session is None:
        return
    api = Client(session.get("api_base"), session)
    login = DeviceLogin(api, (xbmc.getInfoLabel("System.FriendlyName") or "Kodi")[:60])
    try:
        code = login.start()
    except ApiError as failure:
        xbmc.log(f"[TypeType] sign-in: {failure.status} {failure.code} {failure.request_id} {failure}", xbmc.LOGWARNING)
        xbmcgui.Dialog().ok("TypeType", text(errors.describe_sign_in(failure)))
        return
    page = instance.device_link(session.get("api_base"), code)
    dialog = xbmcgui.DialogProgress()
    dialog.create(text(30030), text(30031, page.split("?")[0]) + "\n[B]" + code + "[/B]")
    monitor = xbmc.Monitor()
    deadline = time.monotonic() + login.expires_in
    outcome = "expired"
    try:
        while time.monotonic() < deadline and not dialog.iscanceled():
            left = max(deadline - time.monotonic(), 0)
            dialog.update(int(100 * left / login.expires_in))
            if monitor.waitForAbort(login.interval):
                return
            try:
                outcome = login.poll()
            except ApiError:
                outcome = "pending"
            if outcome not in ("pending", "slow_down"):
                break
        else:
            if dialog.iscanceled():
                return
    finally:
        dialog.close()
    if outcome == "approved":
        name = ""
        try:
            name = (api.get("auth/me") or {}).get("name", "")
        except ApiError:
            pass
        xbmcgui.Dialog().notification("TypeType", text(30023, name or ADDON.getSettingString("server")))
        xbmc.executebuiltin("Container.Refresh")
    elif outcome == "denied":
        xbmcgui.Dialog().ok("TypeType", text(30033))
    elif outcome == "disabled":
        xbmcgui.Dialog().ok("TypeType", text(30035))
    else:
        xbmcgui.Dialog().ok("TypeType", text(30032))


def sign_out():
    session = store()
    base = session.get("api_base")
    if base and session.get("access_token"):
        try:
            Client(base, session).logout()
        except ApiError:
            pass
    session.clear()
    xbmcgui.Dialog().notification("TypeType", text(30024))
    xbmc.executebuiltin("Container.Refresh")
