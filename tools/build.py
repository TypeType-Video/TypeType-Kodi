"""build.py [REPOSITORY_URL]: writes dist/ with the add-on zip, the repository add-on zip, addons.xml and its md5,
laid out as a Kodi repository served from REPOSITORY_URL."""
import hashlib
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
PLUGIN_ID = "plugin.video.typetype"
REPO_ID = "repository.typetype"
PLUGIN_FILES = ["addon.xml", "main.py", "LICENSE", "resources"]
DEFAULT_URL = "https://typetype-video.github.io/TypeType-Kodi/"


def version(addon_xml):
    match = re.search(r'<addon\s[^>]*version="([^"]+)"', addon_xml)
    if match is None:
        raise SystemExit("no version in addon.xml")
    return match.group(1)


def add_tree(archive, source, prefix):
    if source.is_file():
        archive.write(source, f"{prefix}/{source.name}")
        return
    for path in sorted(source.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            archive.write(path, f"{prefix}/{path.relative_to(source.parent)}")


def checksum(target):
    """Kodi checks each download against <zip>.sha256, as the repository declares sha256 hashes."""
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    target.with_name(target.name + ".sha256").write_text(digest, encoding="utf-8")


def plugin_zip():
    addon_xml = (ROOT / "addon.xml").read_text(encoding="utf-8")
    target = DIST / PLUGIN_ID / f"{PLUGIN_ID}-{version(addon_xml)}.zip"
    target.parent.mkdir(parents=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in PLUGIN_FILES:
            add_tree(archive, ROOT / name, PLUGIN_ID)
    checksum(target)
    publish_icon(PLUGIN_ID, "resources/icon.png")
    return addon_xml


def publish_icon(addon_id, asset):
    """Before an add-on is installed, Kodi shows the icon it reads from <repository>/<add-on id>/<asset path>."""
    target = DIST / addon_id / asset
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "resources" / "icon.png", target)


def repository_zip(url):
    addon_xml = (ROOT / "repository" / "addon.xml").read_text(encoding="utf-8").replace("@URL@", url)
    target = DIST / REPO_ID / f"{REPO_ID}-{version(addon_xml)}.zip"
    target.parent.mkdir(parents=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{REPO_ID}/addon.xml", addon_xml)
        archive.write(ROOT / "resources" / "icon.png", f"{REPO_ID}/icon.png")
    checksum(target)
    publish_icon(REPO_ID, "icon.png")
    shutil.copy(target, DIST / target.name)
    return addon_xml


def folder_pages():
    """Kodi browses a source as a folder by reading the links of its page, and GitHub Pages lists no folder by itself.
    Each page lists every file of its folder: Kodi caches a listing and treats any file missing from it as absent,
    so a page that only linked the zip made addons.xml unreadable until Kodi restarted. Subfolders stay unlisted, so
    the zip install dialog shows only the repository zip."""
    for folder in [DIST, *sorted(p for p in DIST.rglob("*") if p.is_dir())]:
        names = [p.name for p in sorted(folder.iterdir()) if p.is_file()]
        links = "".join(f'<a href="{n}">{n}</a><br>\n' for n in names)
        (folder / "index.html").write_text(
            '<!DOCTYPE html>\n<html><head><meta charset="utf-8"><title>TypeType for Kodi</title></head>\n'
            f"<body>\n{links}</body></html>\n", encoding="utf-8")


def body(addon_xml):
    return re.sub(r"^<\?xml[^>]*\?>\s*", "", addon_xml).strip()


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_URL
    if not url.endswith("/"):
        url += "/"
    shutil.rmtree(DIST, ignore_errors=True)
    DIST.mkdir()
    addons = [plugin_zip(), repository_zip(url)]
    index = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n' + \
        "\n".join(body(a) for a in addons) + "\n</addons>\n"
    (DIST / "addons.xml").write_text(index, encoding="utf-8")
    (DIST / "addons.xml.md5").write_text(hashlib.md5(index.encode()).hexdigest(), encoding="utf-8")
    folder_pages()
    print(f"dist/ ready for {url}")


if __name__ == "__main__":
    main()
