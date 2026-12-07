PLUGIN_MESSAGES = {
    "plugin_timeout": 30050,
    "plugin_error": 30051,
    "plugin_invalid_output": 30051,
    "plugin_disabled": 30052,
    "plugin_bad_input": 30053,
    "plugin_unsupported": 30054,
    "upstream_unavailable": 30055,
    "upstream_not_found": 30056,
    "upstream_blocked": 30057,
}

# A video YouTube refuses to everyone, with the reason the server names; the viewer gets its YouTube page.
YOUTUBE_BLOCKS = {
    "age_restricted": 30060,
    "youtube_session_required": 30061,
    "members_only": 30062,
    "private_content": 30063,
    "geographic_restriction": 30064,
    "paid_content": 30065,
    "content_unavailable": 30066,
}
WATCH_ON_YOUTUBE = 30067

UNREACHABLE = 30036
SIGN_IN = 30038
SERVER = 30040
UNPLAYABLE = 30041


def describe(error):
    """The string id and its arguments for a failed call. Plugin failures name the plugin, so the viewer knows the
    fault is the plugin's or its site's, not TypeType's."""
    code = getattr(error, "code", "")
    plugin = getattr(error, "plugin", "")
    if plugin and code in PLUGIN_MESSAGES:
        return PLUGIN_MESSAGES[code], [plugin]
    if getattr(error, "youtube_url", "") and code in YOUTUBE_BLOCKS:
        return YOUTUBE_BLOCKS[code], []
    status = getattr(error, "status", None)
    if status == 0:
        return UNREACHABLE, []
    if status == 401:
        return SIGN_IN, []
    if code in ("no_playable_streams", "playback_unavailable"):
        return UNPLAYABLE, []
    return SERVER, []
