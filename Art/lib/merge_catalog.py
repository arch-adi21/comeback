#!/usr/bin/env python3
"""Merges every family's manifest shards into ONE catalog, checks each look's pictures, and writes the distributable folder.
Usage: python3 -I lib/merge_catalog.py            (run from Art/)
Output: catalog/dist/catalog.json + only the ACCEPTED webp files; catalog/rejected.json lists what failed and why.
A look is accepted only if all 5 stage pictures exist, are not blank, are not clipped by the frame, show something that grows,
and stay small."""
import glob, json, os, shutil, sys
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
CAT = os.path.join(os.path.dirname(HERE), "catalog")
DIST = os.path.join(CAT, "dist")

def stats(path):
    im = Image.open(path).convert("RGBA")
    a = im.getchannel("A")
    w, h = im.size
    px = a.point(lambda v: 255 if v > 12 else 0)
    bbox = px.getbbox()
    pxd = list(px.get_flattened_data()) if hasattr(px, "get_flattened_data") else list(px.getdata())
    cover = sum(1 for v in pxd if v) / float(w * h)
    edge = 0
    data = px.load()
    for x in range(w):
        edge += (data[x, 0] > 0) + (data[x, h - 1] > 0)
    for y in range(h):
        edge += (data[0, y] > 0) + (data[w - 1, y] > 0)
    # brightness of the visible pixels, so an all-black render is caught
    flat = (lambda im_: list(im_.get_flattened_data()) if hasattr(im_, "get_flattened_data") else list(im_.getdata()))
    rgb = flat(im.convert("RGB")); alpha = flat(a)
    vis = [sum(p) / 3 for p, v in zip(rgb, alpha) if v > 12]
    lum = sum(vis) / len(vis) if vis else 0
    glow = sum(1 for p, v in zip(rgb, alpha) if v > 12 and max(p) > 215)          # bright, emissive-looking pixels
    # visual detail: how many edge pixels the picture has (more parts and ornaments means more edges)
    edges = im.convert("L").filter(ImageFilter.FIND_EDGES)
    detail = sum(1 for v, m in zip(flat(edges), pxd) if m and v > 28)
    return {"cover": cover, "bbox": bbox, "edge": edge, "lum": lum, "detail": detail, "glow": glow, "kb": os.path.getsize(path) / 1024}

def check(folder, e):
    base = e["id"]
    s = []
    for st in range(1, 6):
        p = os.path.join(folder, "%s_s%d.webp" % (base, st))
        if not os.path.exists(p): return ["missing stage %d" % st]
        s.append(stats(p))
    why = []
    if s[0]["cover"] < 0.03: why.append("stage 1 nearly empty (%.1f%%)" % (100 * s[0]["cover"]))
    if s[4]["cover"] > 0.72: why.append("stage 5 fills the frame (%.0f%%)" % (100 * s[4]["cover"]))
    if any(x["edge"] > 14 for x in s): why.append("clipped by the frame")
    if any(x["lum"] < 18 for x in s): why.append("too dark / blank")
    # The camera zooms out as a look grows, so raw detail can dip even when the look is clearly grander.
    # Grander means: more detail, or clearly more glow with detail not collapsing.
    more_detail = s[4]["detail"] >= s[0]["detail"] * 1.15
    more_glow = s[4]["glow"] >= s[0]["glow"] * 1.1 + 10 and s[4]["detail"] >= s[0]["detail"] * 0.3
    more_area = s[4]["cover"] >= s[0]["cover"] * 1.3 and s[4]["detail"] >= s[0]["detail"] * 0.5   # wreath, rings, wings widen the footprint
    if not (more_detail or more_glow or more_area): why.append("stage 5 shows no more detail or glow than stage 1")
    if any(s[i + 1]["detail"] < s[i]["detail"] * 0.45 for i in range(4)): why.append("a stage collapses in detail")
    if sum(x["kb"] for x in s) > 160: why.append("too large (%d KB)" % sum(x["kb"] for x in s))
    return why

def main():
    accepted, rejected = [], []
    os.makedirs(DIST, exist_ok=True)
    for f in glob.glob(os.path.join(DIST, "*")): os.remove(f)
    for fam in sorted(os.listdir(CAT)):
        folder = os.path.join(CAT, fam)
        if not os.path.isdir(folder) or fam in ("dist", "demo"): continue
        entries = []
        for part in sorted(glob.glob(os.path.join(folder, "manifest.shard*.json"))):
            entries += json.load(open(part))
        seen = set()
        for e in sorted(entries, key=lambda x: x["seed"]):
            if e["id"] in seen: continue
            seen.add(e["id"])
            why = check(folder, e)
            if why:
                rejected.append({"id": e["id"], "family": fam, "why": why}); continue
            for st in range(1, 6):
                shutil.copy(os.path.join(folder, "%s_s%d.webp" % (e["id"], st)), DIST)
            accepted.append({k: e[k] for k in ("id", "name", "family", "kind", "tags", "accent", "palette", "stages")})
    # make names unique across the whole catalog ("Gilded Spire" twice becomes "Gilded Spire II")
    names = {}
    for e in accepted:
        n = names.get(e["name"], 0) + 1; names[e["name"]] = n
        if n > 1: e["name"] = "%s %s" % (e["name"], ["", "II", "III", "IV", "V", "VI", "VII", "VIII"][min(n - 1, 7)])
    json.dump(accepted, open(os.path.join(DIST, "catalog.json"), "w"), indent=0)
    json.dump(rejected, open(os.path.join(CAT, "rejected.json"), "w"), indent=1)
    fams = {}
    for e in accepted: fams[e["family"]] = fams.get(e["family"], 0) + 1
    total_kb = sum(os.path.getsize(os.path.join(DIST, f)) for f in os.listdir(DIST)) / 1024
    print("ACCEPTED %d looks %s | REJECTED %d | dist size %.1f MB" % (len(accepted), fams, len(rejected), total_kb / 1024))
    for r in rejected[:12]: print("  rejected", r["id"], "-", "; ".join(r["why"]))

if __name__ == "__main__":
    main()
