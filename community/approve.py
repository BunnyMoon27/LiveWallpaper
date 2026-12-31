"""Adds a shared wallpaper to the gallery. Run by .github/workflows/community.yml when the owner labels an issue "approved"."""
import io, json, os, re, sys, urllib.request, zipfile

MAX = 25 << 20
NAMES = re.compile(r"^(scene|bunwallpaper)\.json$|^[A-Za-z0-9]{1,39}\.(jpg|jpeg|png|webp|bmp|mp3|ogg|wav|glb|frag|vert|json)$")


def read(body, title, author, number, fetch, folder):
    link = re.search(r"https://github\.com/user-attachments/files/\d+/[^\s)\"'<>]+\.zip", body or "")
    if not link:
        sys.exit("No .zip file in this issue.")
    data = fetch(link.group(0))
    if len(data) > MAX:
        sys.exit("The file is too large.")
    z = zipfile.ZipFile(io.BytesIO(data))
    if z.testzip() or any(not NAMES.match(n) for n in z.namelist()):
        sys.exit("The file is damaged or holds something it should not.")
    info = json.loads(z.read("bunwallpaper.json"))
    if info.get("kind") != "scene" or json.loads(z.read("scene.json")).get("from") == "we":
        sys.exit("Only people's own scenes.")
    thumb = z.read("thumb.jpg")
    if not thumb.startswith(b"\xff\xd8") or len(thumb) > 1 << 20:
        sys.exit("The preview picture is not usable.")
    index = os.path.join(folder, "index.json")
    items = [i for i in json.load(open(index, encoding="utf-8")) if i["id"] != number]
    tags = re.search(r"\*\*Tags\*\*[^\n]*\n+([^\n]*)", body)
    tags = tags.group(1).strip()[:200] if tags and not tags.group(1).startswith("I made this") else ""
    title = re.sub(r"^\[Wallpaper\]\s*", "", title).strip()[:80] or str(info.get("name"))[:80]
    # The name typed in the app, if any; the GitHub account is kept beside it.
    by = re.search(r"\*\*By\*\*[^\n]*\n([^\n*]*)", body)
    name = re.sub(r"[<>\[\]`#@]", "", by.group(1)).strip()[:30] if by else ""
    items.append({"id": number, "title": title, "author": name or author, "github": author, "tags": tags, "file": link.group(0)})
    os.makedirs(os.path.join(folder, "thumbs"), exist_ok=True)
    open(os.path.join(folder, "thumbs", f"{number}.jpg"), "wb").write(thumb)
    json.dump(items, open(index, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    e = os.environ
    read(e["BODY"], e["TITLE"], e["AUTHOR"], int(e["NUMBER"]), lambda u: urllib.request.urlopen(u, timeout=60).read(MAX + 1), "community")
