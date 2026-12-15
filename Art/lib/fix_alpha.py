#!/usr/bin/env python3
"""Patches translucency into an exported .usdz. Blender's USD exporter writes opacity 1 for every material, so materials
tagged "<name>__a<percent>" (see lib/mystic.py mat()) get inputs:opacity = percent/100 here.
Usage: fix_alpha.py file.usdz     (rewrites the file in place)"""
import os, re, subprocess, sys, tempfile, shutil

def main(path):
    path = os.path.abspath(path)
    tmp = tempfile.mkdtemp(prefix="fixalpha_")
    try:
        usda = os.path.join(tmp, "model.usda")
        subprocess.run(["/usr/bin/usdcat", path, "-o", usda], check=True, capture_output=True)
        out, current, patched, tagged = [], None, 0, 0
        for line in open(usda, encoding="utf-8"):
            m = re.match(r'\s*def Material "([^"]+)"', line)
            if m:
                current = m.group(1)
                if re.search(r"__a\d+$", current): tagged += 1
            if current:
                a = re.search(r"__a(\d+)$", current)
                if a and re.match(r"\s*float inputs:opacity = ", line):
                    line = re.sub(r"= .*$", "= %s" % repr(int(a.group(1)) / 100.0), line.rstrip("\n")) + "\n"
                    patched += 1
            out.append(line)
        open(usda, "w", encoding="utf-8").writelines(out)
        new = os.path.join(tmp, "out.usdz")
        subprocess.run(["/usr/bin/usdzip", new, usda], check=True, capture_output=True)
        shutil.move(new, path)
        print("FIX_ALPHA %s: %d translucent materials tagged, %d opacity values patched" % (os.path.basename(path), tagged, patched))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    main(sys.argv[1])
