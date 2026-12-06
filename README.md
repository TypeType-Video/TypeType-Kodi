<div align="center">
  <img src="https://raw.githubusercontent.com/TypeType-Video/TypeType/main/assets/banner.svg" alt="TypeType" width="100%">
  <h1>TypeType for Kodi</h1>
  <p>Watch your TypeType server from Kodi.</p>
</div>

You want to know the current position of TypeType about AI ? Go check [this](https://github.com/TypeType-Video/TypeType/blob/dev/AI_TRANSPARENCY.md).

A Kodi add-on for your TypeType server: sign in with a code, then watch your subscriptions, home, history, watch
later, favorites, playlists and search, on every service your server offers, plugin services included. Your
position and history are saved on the server, so the web, Android and TV apps pick up where Kodi stopped.

## Requirements

- Kodi 21 (Omega) or later.
- InputStream Adaptive. Kodi installs it with the add-on on most systems; on a Linux desktop, install your
  distribution's `kodi-inputstream-adaptive` package.
- A TypeType server whose administrator allows signing in with a code.

## Install

1. In Kodi, open Settings, System, Add-ons, and turn on Unknown sources.
2. Open Settings, File manager, Add source, enter `https://typetype-video.github.io/TypeType-Kodi/`, and press OK.
3. Open Add-ons, Install from zip file, pick that source, then `repository.typetype-1.0.0.zip`.
4. Open Install from repository, TypeType repository, Video add-ons, TypeType, and install it. Updates then come
   through the repository.

## Sign in

1. Open the add-on settings and enter your server address, such as `typetype.example.org`.
2. Press Sign in. Kodi shows a code and a link.
3. Open the link on your phone or computer, sign in to TypeType, and enter the code.

Without signing in, you can still search and browse the services, but your library and progress stay empty.

## Playback

- Videos resume where you stopped; Kodi asks whether to resume or start from the beginning.
- Maximum video quality (default 1080p) sets the highest resolution the add-on asks for. At equal resolution it
  prefers H.264, which small boxes decode in hardware.
- When a plugin service fails, the message names the plugin or the site it reads from, as in the other apps.

## Development

```sh
python3 -m unittest discover -s tests -t .
python3 tools/strings.py
python3 tools/build.py [repository URL]
```

`tools/strings.py` writes the English and French string files from one table. `tools/build.py` writes `dist/`:
the add-on zip, the repository add-on zip, `addons.xml`, and the checksums Kodi verifies.

## License

GPL-3.0-only. See [LICENSE](LICENSE).
