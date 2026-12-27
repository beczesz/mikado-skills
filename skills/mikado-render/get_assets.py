#!/usr/bin/env python3
"""Get the CC0 sky, textures and plants from Poly Haven (polyhaven.com). Powered by Poly Haven.

Without --yes it only lists the files and the total size. With --yes it downloads what is missing
and checks every file against the MD5 that Poly Haven publishes. Standard library only.
"""
import argparse, concurrent.futures as cf, hashlib, json, os, sys, urllib.request

UA = {"User-Agent": "mikado-render/0.1 (architecture still images)"}
HDRI = ["kloofendal_48d_partly_cloudy_puresky"]
TEXTURE = ["clay_roof_tiles_03", "painted_plaster_wall", "brown_planks_05", "concrete_floor_01", "leafy_grass"]
MODEL = ["tree_small_02", "island_tree_02", "grass_medium_01", "dandelion_01"]
MAPS = ("Diffuse", "Rough", "Displacement")
HOST = "https://dl.polyhaven.org/"


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120)


def plan(asset):
    data = json.load(fetch("https://api.polyhaven.com/files/" + asset))
    if asset in HDRI:
        files = [(asset + ".exr", data["hdri"]["4k"]["exr"])]
    elif asset in MODEL:
        blend = data["blend"]["2k"]["blend"]
        files = [(asset + ".blend", blend)] + list(blend.get("include", {}).items())
    else:
        files = [(m + ".jpg", data[m]["2k"]["jpg"]) for m in MAPS]
    return [(asset, name, f["url"], f["size"], f["md5"]) for name, f in files]


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def get(root, item):
    asset, name, url, _, want = item
    path = os.path.realpath(os.path.join(root, asset, name))
    if not path.startswith(os.path.realpath(root) + os.sep) or not url.startswith(HOST):
        return "refused: " + asset + "/" + name
    if os.path.exists(path) and md5(path) == want:
        return None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with fetch(url) as r, open(path + ".part", "wb") as f:
        while True:
            block = r.read(1 << 20)
            if not block:
                break
            f.write(block)
    if md5(path + ".part") != want:
        os.remove(path + ".part")
        return "checksum failed: " + asset + "/" + name
    os.replace(path + ".part", path)
    return None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", default=os.path.join(os.path.expanduser("~"), "mikado-render-assets"))
    p.add_argument("--yes", action="store_true", help="download now; ask the user first")
    a = p.parse_args()
    with cf.ThreadPoolExecutor(6) as ex:
        items = [i for part in ex.map(plan, HDRI + TEXTURE + MODEL) for i in part]
        todo = [i for i in items if not os.path.exists(os.path.join(a.out, i[0], i[1]))]
        print("Source: Poly Haven, licence CC0 (https://polyhaven.com/license)")
        print(f"{len(items)} files, {sum(i[3] for i in items) / 1e6:.0f} MB in all; missing: {len(todo)} files, {sum(i[3] for i in todo) / 1e6:.0f} MB")
        print("Folder:", a.out)
        if not a.yes:
            print("Nothing was downloaded. Run again with --yes after the user agrees.")
            return 0
        bad = [r for r in ex.map(lambda i: get(a.out, i), items) if r]
    print("\n".join(bad) if bad else "All files are present and match their checksums.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
