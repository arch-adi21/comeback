"""Renders transparent still images of an exported asset at every tier: Art/tiers/<name>_t<1..5>.png
Usage: ASSET=hero blender --factory-startup -b -P src/render_tiers.py
Uses the exported .usdz (exactly what the app shows), not the asset script, so it works for every asset."""
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import mystic as M

name = os.environ["ASSET"]
AZ = float(os.environ.get("AZ", "35")); EL = float(os.environ.get("EL", "10"))
RES = int(os.environ.get("RES", "720"))
M.reset()
bpy.ops.wm.usd_import(filepath=os.path.join(M.OUT, name + ".usdz"))
s = bpy.context.scene

# The importer ignores UsdPreviewSurface opacity, so re-apply it from the "__a<percent>" tag in each material name.
import re
for m in bpy.data.materials:
    mm = re.search(r"__a(\d+)$", m.name)
    if not mm or not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            for l in list(n.inputs["Alpha"].links): m.node_tree.links.remove(l)
            n.inputs["Alpha"].default_value = int(mm.group(1)) / 100.0
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass

def descendants(o):
    out = []
    for c in o.children:
        out.append(c); out += descendants(c)
    return out

tiers = {}
for o in bpy.data.objects:
    n = o.name.lower()
    if n.startswith("tier"):
        digits = "".join(ch for ch in n[4:] if ch.isdigit())
        if digits: tiers[int(digits[:1])] = o
print("TIERS_FOUND", sorted(tiers))

def bounds():
    pts = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and not o.hide_render:
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi

lo, hi = bounds()
center = (lo + hi) / 2; size = max((hi - lo).x, (hi - lo).y, (hi - lo).z)
print("BOUNDS", tuple(round(v, 2) for v in lo), tuple(round(v, 2) for v in hi))

s.render.engine = 'BLENDER_EEVEE'
s.render.resolution_x = s.render.resolution_y = RES
s.render.film_transparent = True
s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
s.view_settings.view_transform = 'Standard'
try: s.eevee.taa_render_samples = 24
except Exception: pass
w = bpy.data.worlds.new("w"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.04, 0.03, 0.08, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
s.world = w
tgt = bpy.data.objects.new("tgt", None); s.collection.objects.link(tgt); tgt.location = center
def light(n, loc, energy, color):
    d = bpy.data.lights.new(n, 'AREA'); d.energy = energy; d.size = 3.0; d.color = color
    o = bpy.data.objects.new(n, d); s.collection.objects.link(o); o.location = center + Vector(loc)
    c = o.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
k = size / 1.2
light("key", (2.5 * k, -2.5 * k, 3.2 * k), 220 * k * k, (1.0, 0.9, 0.75))
light("rim", (-3 * k, 2.5 * k, 2.0 * k), 170 * k * k, (0.6, 0.65, 1.0))
light("fill", (0, 3 * k, 0.5 * k), 40 * k * k, (1, 1, 1))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam
cam.data.lens = 55
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
full_size = size
a, e = math.radians(AZ), math.radians(EL)

for k_tier in range(1, 6):
    for t, root in tiers.items():
        for o in [root] + descendants(root):
            o.hide_render = t > k_tier
            o.hide_viewport = t > k_tier
    # frame this tier tightly, but never smaller than 60% of the full-size framing, so growth still reads
    lo, hi = bounds()
    c2 = (lo + hi) / 2; sz = max(max((hi - lo).x, (hi - lo).y, (hi - lo).z), full_size * 0.6)
    tgt.location = c2
    dist = sz * 2.35
    cam.location = c2 + Vector((math.cos(a) * dist * math.cos(e), math.sin(a) * dist * math.cos(e), dist * math.sin(e)))
    s.render.filepath = os.path.join(M.ART, "tiers", "%s_t%d.png" % (name, k_tier))
    bpy.ops.render.render(write_still=True)
    print("TIER_RENDERED", name, k_tier)
