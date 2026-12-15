"""LIFE MONUMENT: "The Moon Well Garden". Round stone well of glowing water under a crescent-moon arch, 5 tiers.
Debug: TIER_MAX=n env renders only tiers<=n to previews/dbg_life_<n>_*.png (no export)."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import mystic as M

NAME = "monument_life"
M.reset()
root = M.group(NAME)
T = {i: M.group("tier%d" % i, root) for i in range(1, 6)}
STONE, STONE_L, GOLD, BRONZE = M.stone(), M.stone_light(), M.gold(), M.bronze()
GEM, GLOW = M.gem("life"), M.glow("life")
def E(name, base, em, s=1.8, rough=0.4, a=1.0): return M.mat(name, base, 0.0, rough, emit=em, emit_strength=s, alpha=a)
WATER = E("Water", (0.55, 1.0, 0.78), (0.40, 0.95, 0.70), 2.6, 0.1)
MOON = E("Moon", (0.62, 1.0, 0.80), (0.45, 1.0, 0.72), 1.1, 0.3)
LAMP = E("Lamp", (1.0, 0.72, 0.28), (1.0, 0.62, 0.18), 2.2)
PINK = E("Pink", (1.0, 0.40, 0.70), (1.0, 0.30, 0.62), 1.8)
CYAN = E("Cyan", (0.30, 0.90, 1.0), (0.2, 0.85, 1.0), 1.8)
VIOLET = E("Violet", (0.70, 0.50, 1.0), (0.6, 0.4, 1.0), 1.8)
PETAL = E("Petal", (1.0, 0.65, 0.82), (1.0, 0.55, 0.78), 1.6)
SPARK = E("Spark", (1.0, 0.92, 0.55), (1.0, 0.88, 0.45), 2.6)
FLY = E("Firefly", (0.85, 1.0, 0.35), (0.8, 1.0, 0.3), 2.4)
SHAFT = E("Shaft", (0.55, 1.0, 0.75), (0.5, 1.0, 0.7), 1.0, 0.5, 0.15)
INLAY = E("Inlay", (0.35, 0.9, 0.5), (0.3, 0.95, 0.5), 0.9)
MOSS = M.mat("Moss", (0.10, 0.38, 0.12), 0.0, 0.9)
LEAF = M.mat("Leaf", (0.10, 0.40, 0.13), 0.0, 0.7)
LEAF2 = M.mat("Leaf2", (0.18, 0.55, 0.16), 0.0, 0.7)
WOOD = M.mat("Wood", (0.36, 0.20, 0.10), 0.0, 0.7)
FLOWERS = [PINK, CYAN, LAMP, VIOLET, GEM]
PZ = 0.12
rnd = random.Random(11)
def pol(r, a, z=0.0): return (r * math.cos(a), r * math.sin(a), z)
def blocked(a):
    d = math.degrees(a) % 360
    for c, w in ((200, 13), (335, 10), (75, 14), (17, 12), (163, 12)):
        if abs((d - c + 180) % 360 - 180) < w: return True
    return False

# ---------- helpers ----------
def mesh_obj(bm, name, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    for p in me.polygons: p.use_smooth = smooth
    o.location = loc; o.rotation_euler = rot
    if parent: o.parent = parent
    return o

def tube(pts, radii, mat, parent, name="tube", verts=8, twist=0.0, ell=1.0):
    pts = [Vector(p) for p in pts]; n = len(pts)
    tans = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    ref = Vector(min(((1, 0, 0), (0, 1, 0), (0, 0, 1)), key=lambda r: abs(Vector(r).dot(tans[0]))))
    bm = bmesh.new(); rings = []
    for i in range(n):
        t = tans[i]; nn = (ref - t * ref.dot(t)).normalized(); bb = t.cross(nn); ring = []
        for k in range(verts):
            ph = 2 * math.pi * k / verts + twist * i
            ring.append(bm.verts.new(pts[i] + nn * math.cos(ph) * radii[i] * ell + bb * math.sin(ph) * radii[i] / ell))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(verts):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % verts], rings[i + 1][(k + 1) % verts], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(bm, name, mat, parent)

def catmull(pts, radii, sub=4):
    P, R = [], []; n = len(pts)
    for i in range(n - 1):
        p0 = Vector(pts[max(i - 1, 0)]); p1 = Vector(pts[i]); p2 = Vector(pts[i + 1]); p3 = Vector(pts[min(i + 2, n - 1)])
        for s in range(sub):
            u = s / sub
            P.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
            R.append(radii[i] * (1 - u) + radii[i + 1] * u)
    P.append(Vector(pts[-1])); R.append(radii[-1])
    return P, R

def crescent(R, r, d, th, loc, mat, parent, name="crescent", up=False, n=40, bevel=0.005):
    """Crescent in the XZ plane (y = thickness). Outer circle R at origin, inner circle r shifted down by d.
    up=False: tips point down (an arch). up=True: tips point up (a cradle)."""
    zt = (r * r - R * R - d * d) / (2 * d); xt = math.sqrt(R * R - zt * zt)
    ao = math.atan2(zt, xt); ai = math.atan2(zt + d, xt)
    P = [(R * math.cos(ao + (math.pi - 2 * ao) * i / n), R * math.sin(ao + (math.pi - 2 * ao) * i / n)) for i in range(n + 1)]
    P += [(r * math.cos(math.pi - ai - (math.pi - 2 * ai) * i / n), -d + r * math.sin(math.pi - ai - (math.pi - 2 * ai) * i / n))
          for i in range(n + 1)]
    if up: P = [(x, -z) for x, z in P]
    bm = bmesh.new()
    f = [bm.verts.new((x, th / 2, z)) for x, z in P]; b = [bm.verts.new((x, -th / 2, z)) for x, z in P]
    bm.faces.new(f); bm.faces.new(b[::-1]); m = len(P)
    for i in range(m): bm.faces.new((f[i], b[i], b[(i + 1) % m], f[(i + 1) % m]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    o = mesh_obj(bm, name, mat, parent, loc, smooth=False)
    if bevel: M.bevel_all(o, bevel)
    return o, zt, xt

def lantern(x, y, z0, parent, rotz=0.0, scale=1.0, light=LAMP):
    g = M.group("lantern", parent); g.location = (x, y, z0); g.rotation_euler = (0, 0, rotz); s = scale
    M.cyl(0.05 * s, 0.03 * s, (0, 0, 0.015 * s), STONE, g, verts=8, bevel=0.004, name="l_base")
    M.cyl(0.018 * s, 0.07 * s, (0, 0, 0.065 * s), STONE_L, g, verts=8, bevel=0.003, name="l_post")
    M.cyl(0.04 * s, 0.015 * s, (0, 0, 0.108 * s), STONE_L, g, verts=8, bevel=0.003, name="l_ledge")
    M.box((0.05 * s, 0.05 * s, 0.055 * s), (0, 0, 0.145 * s), light, g, bevel=0.004, name="l_light")
    for a in range(4):
        M.box((0.008 * s, 0.008 * s, 0.06 * s), (0.027 * s * (1 if a % 2 == 0 else -1), 0.027 * s * (1 if a < 2 else -1), 0.145 * s),
              GOLD, g, bevel=0.002, name="l_bar")
    M.cone(0.062 * s, 0.05 * s, (0, 0, 0.2 * s), STONE, g, verts=4, r2=0.01 * s, rot=(0, 0, math.pi / 4), bevel=0.003, name="l_roof")
    M.sphere(0.013 * s, (0, 0, 0.235 * s), GOLD, g, seg=8, name="l_fin")
    return g

def flower(x, y, z, parent, mat, s=1.0, petals=6):
    h = rnd.uniform(0.04, 0.085) * s
    M.cyl(0.0035, h, (x, y, z + h / 2), LEAF, parent, verts=5, bevel=0, name="stem")
    top = z + h
    M.sphere(0.009 * s, (x, y, top + 0.003), SPARK, parent, seg=8, name="fl_c")
    ph = rnd.uniform(0, 6.28)
    for k in range(petals):
        a = ph + 2 * math.pi * k / petals
        M.gem_mesh(0.011 * s, (x + math.cos(a) * 0.016 * s, y + math.sin(a) * 0.016 * s, top + 0.004 * s), mat, parent, stretch=1.9,
                   rot=(math.sin(a) * 1.15, -math.cos(a) * 1.15, 0), name="petal")
    M.cone(0.008, 0.02, (x + 0.01, y, z + h * 0.5), LEAF2, parent, verts=4, r2=0.0, rot=(0, 1.1, 0), name="fl_leaf")

def tuft(x, y, z, parent, s=1.0):
    for k in range(3):
        a = rnd.uniform(0, 6.28); tl = rnd.uniform(0.2, 0.5)
        M.cone(0.008 * s, rnd.uniform(0.04, 0.07) * s, (x + math.cos(a) * 0.006, y + math.sin(a) * 0.006, z + 0.025 * s),
               rnd.choice((LEAF, LEAF2)), parent, verts=4, r2=0.0, rot=(math.sin(a) * tl, -math.cos(a) * tl, 0), name="blade")

def orb(p, parent, mat, r=0.03, name="orb"):
    M.sphere(r, p, mat, parent, scale=(1, 1, 1.15), seg=10, name=name)
    M.cyl(r * 0.5, r * 0.45, (p[0], p[1], p[2] + r * 1.15), GOLD, parent, verts=8, bevel=0, name="orb_cap", r2=r * 0.3)
    M.cyl(r * 0.3, r * 0.3, (p[0], p[1], p[2] - r * 1.1), GOLD, parent, verts=8, bevel=0, name="orb_foot")
    M.torus(r * 1.02, r * 0.07, p, GOLD, parent, seg=16, minor=6, name="orb_ring")

# =============== TIER 1: well, moon arch, two lanterns, garden base ===============
t1 = T[1]
M.cyl(0.60, 0.07, (0, 0, 0.035), STONE, t1, verts=48, bevel=0.01, name="base_dark")
M.cyl(0.56, 0.06, (0, 0, 0.095), STONE_L, t1, verts=48, bevel=0.01, name="base_mid")
M.cyl(0.52, 0.02, (0, 0, 0.11), MOSS, t1, verts=48, bevel=0.0, name="moss")
M.torus(0.56, 0.010, (0, 0, 0.125), GOLD, t1, seg=64, minor=8, name="base_gold")
M.torus(0.60, 0.008, (0, 0, 0.06), GOLD, t1, seg=64, minor=8, name="base_gold2")
M.torus(0.47, 0.006, (0, 0, PZ + 0.004), GLOW, t1, seg=80, minor=6, name="inlay")
M.torus(0.41, 0.003, (0, 0, PZ + 0.004), GOLD, t1, seg=80, minor=6, name="inlay_gold")
for i in range(18):  # rim stones
    a = 2 * math.pi * i / 18
    M.box((0.1, 0.045, 0.035), pol(0.575, a, 0.1), STONE_L if i % 2 else STONE, t1, bevel=0.008, rot=(0, 0, a + math.pi / 2), name="rimstone")
# the well
M.cyl(0.17, 0.15, (0, 0, 0.195), STONE, t1, verts=24, bevel=0, name="well_core")
for layer in range(2):
    N = 14
    for i in range(N):
        a = 2 * math.pi * (i + 0.5 * layer) / N
        M.box((0.078, 0.065, 0.07), pol(0.185, a, PZ + 0.035 + layer * 0.07), STONE_L if (i + layer) % 3 else STONE, t1,
              bevel=0.008, rot=(0, 0, a), name="wellblock")
M.torus(0.19, 0.016, (0, 0, 0.268), GOLD, t1, seg=40, minor=8, name="well_gold")
M.torus(0.152, 0.01, (0, 0, 0.262), GOLD, t1, seg=40, minor=8, name="well_gold_in")
M.cyl(0.155, 0.01, (0, 0, 0.258), WATER, t1, verts=40, bevel=0, name="water")
for k, rr in enumerate((0.05, 0.095, 0.135)):
    M.torus(rr, 0.0022, (0, 0, 0.265), MOON, t1, seg=32, minor=5, name="ripple")
M.cyl(0.13, 0.16, (0, 0, 0.35), SHAFT, t1, verts=24, bevel=0, r2=0.06, name='mist')
M.gem_mesh(0.026, (0, 0, 0.36), GEM, t1, stretch=1.7, name="well_mote")
for i in range(5):
    a = i * 1.26; M.sphere(0.007, pol(0.06 + 0.02 * i, a, 0.29 + 0.035 * i), SPARK, t1, seg=6, name="mote")
for a in (0.4, 1.6, 2.9, 4.2, 5.4):  # runes on well
    M.rune(int(a * 9), 0.024, pol(0.2245, a, PZ + 0.1), GLOW, t1, rot=(math.pi / 2, 0, a - math.pi / 2), name="well_rune")
# crescent moon arch
CR, Cr, Cd = 0.37, 0.32, 0.07
AY = -0.17
CZ = PZ + 0.28
arch, zt, xt = crescent(CR, Cr, Cd, 0.06, (0, AY, CZ), STONE_L, t1, "arch")
crescent(CR, Cr, Cd, 0.068, (0, AY, CZ), INLAY, t1, "arch_inlay")[0].scale = (0.965, 1, 0.965)
crescent(CR, Cr, Cd, 0.04, (0, AY, CZ), GOLD, t1, "arch_gold")[0].scale = (1.035, 1, 1.035)
for sx in (-1, 1):
    M.box((0.1, 0.1, 0.05), (sx * xt, AY, PZ + 0.02), STONE, t1, bevel=0.01, name="foot")
    M.torus(0.05, 0.007, (sx * xt, AY, PZ + 0.045), GOLD, t1, seg=20, minor=6, name="foot_gold")
    M.gem_mesh(0.016, (sx * xt, AY, PZ + 0.062), GEM, t1, stretch=1.4, name="foot_gem")
M.gem_mesh(0.032, (0, AY + 0.028, CZ + CR - 0.045), GEM, t1, stretch=1.6, name="arch_gem")
for i, ang in enumerate(range(35, 150, 16)):
    th = math.radians(ang); rr = CR - 0.04
    M.rune(i * 4 + 2, 0.02, (rr * math.cos(th), AY + 0.027, CZ + rr * math.sin(th)), GLOW, t1, rot=(math.pi / 2, math.pi / 2 - th, 0), name="arch_rune")
# lanterns
for sx, a in ((1, 0.0), (-1, math.pi)):
    lantern(sx * 0.40, 0.08, PZ, t1, rotz=0.4 * sx, scale=1.3)
# grass, bushes, small stones
for _ in range(34):
    a = rnd.uniform(0, 6.28); r = rnd.choice((rnd.uniform(0.3, 0.5), rnd.uniform(0.22, 0.28)))
    if not blocked(a): tuft(r * math.cos(a), r * math.sin(a), PZ, t1, rnd.uniform(0.8, 1.3))
for i in range(11):
    a = 2 * math.pi * i / 11 + 0.2
    if blocked(a): continue
    M.sphere(0.055, pol(0.5, a, PZ + 0.015), LEAF if i % 2 else LEAF2, t1, scale=(1, 1, 0.65), seg=10, name="bush")
    M.sphere(0.01, pol(0.5 + 0.02, a + 0.12, PZ + 0.045), FLOWERS[i % 4], t1, seg=6, name="bud")

# =============== TIER 2: stepping stones, lily pads, glowing flowers ===============
rnd = random.Random(22)
t2 = T[2]
for i in range(6):
    r = 0.50 - i * 0.05
    a = math.radians(-25 + 9 * math.sin(i * 1.1))
    M.cyl(0.04 + 0.006 * (i % 2), 0.028, pol(r, a, PZ + 0.014), STONE_L, t2, verts=10, bevel=0.006, name="step")
    M.cyl(0.03, 0.004, pol(r, a, PZ + 0.029), MOSS if i % 2 else GLOW, t2, verts=10, bevel=0, name="step_top")
for i in range(5):  # lily pads on the well water
    a = i * 1.3 + 0.4; r = 0.045 + 0.028 * (i % 3)
    p = pol(r, a, 0.2645)
    M.cyl(0.036, 0.004, p, LEAF2 if i % 2 else LEAF, t2, verts=14, bevel=0, name="pad")
    M.cone(0.014, 0.005, (p[0] + math.cos(a) * 0.027, p[1] + math.sin(a) * 0.027, 0.267), WATER, t2, verts=3, r2=0.0, name="pad_notch")
for i, a in enumerate((0.9, 3.0)):
    p = pol(0.075, a, 0.268)
    for k in range(6):
        b = 2 * math.pi * k / 6
        M.gem_mesh(0.016, (p[0] + math.cos(b) * 0.014, p[1] + math.sin(b) * 0.014, p[2] + 0.01), PINK if i == 0 else CYAN, t2,
                   stretch=1.8, rot=(math.sin(b) * 0.9, -math.cos(b) * 0.9, 0), name="lotus")
    M.sphere(0.01, (p[0], p[1], p[2] + 0.012), SPARK, t2, seg=6, name="lotus_c")
for i in range(26):
    a = rnd.uniform(0, 6.28); r = rnd.uniform(0.29, 0.5)
    if blocked(a): continue
    flower(r * math.cos(a), r * math.sin(a), PZ, t2, FLOWERS[i % 5], rnd.uniform(0.9, 1.5))
for a in (1.0, 2.2, 3.4, 5.9):  # glowing runes on the moss
    M.rune(int(a * 13), 0.028, pol(0.33, a, PZ + 0.011), GLOW, t2, rot=(0, 0, a), name="floor_rune")

# =============== TIER 3: bridge + stream, wind chimes, charms, floating orbs ===============
rnd = random.Random(33)
t3 = T[3]
A_ST = math.radians(200)
st = M.group("stream", t3); st.rotation_euler = (0, 0, A_ST)
M.box((0.4, 0.07, 0.012), (0.37, 0, PZ + 0.002), WATER, st, bevel=0.003, name="stream_water")
for i in range(8):
    for sy in (-1, 1):
        M.sphere(0.022, (0.2 + i * 0.05, sy * 0.045, PZ + 0.008), STONE_L if i % 2 else STONE, st, scale=(1.2, 0.9, 0.7), seg=8, name="bank")
br = M.group("bridge", t3); br.location = pol(0.40, A_ST, PZ); br.rotation_euler = (0, 0, A_ST - math.pi / 2)
NP = 9
def bz(u): return 0.05 * (1 - u * u)
for i in range(NP):
    u = -1 + 2 * i / (NP - 1); x = u * 0.115
    sl = -0.05 * 2 * u / 0.115
    M.box((0.027, 0.09, 0.009), (x, 0, 0.022 + bz(u)), WOOD, br, bevel=0.002, rot=(0, -math.atan(sl), 0), name="plank")
for sy in (-1, 1):  # stone arch sides
    for i in range(7):
        u = -1 + 2 * i / 6; x = u * 0.105
        M.box((0.04, 0.012, 0.03), (x, sy * 0.049, 0.008 + bz(u)), STONE_L, br, bevel=0.003,
              rot=(0, -math.atan(-0.05 * 2 * u / 0.115), 0), name="arch_stone")
    for u in (-1, -0.5, 0, 0.5, 1):
        x = u * 0.115
        M.cyl(0.005, 0.045, (x, sy * 0.049, 0.05 + bz(u)), GOLD, br, verts=6, bevel=0, name="rail_post")
    rail = [(u * 0.115, sy * 0.049, 0.075 + bz(u)) for u in (-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1)]
    P, R = catmull(rail, [0.004] * 9, 2)
    tube(P, R, GOLD, br, "rail", verts=5)
    M.sphere(0.011, (sy * 0.0 + 0.125, sy * 0.049, 0.085), GLOW, br, seg=6, name="rail_bulb")
    M.sphere(0.011, (-0.125, sy * 0.049, 0.085), GLOW, br, seg=6, name="rail_bulb")
for sx in (-1, 1):
    M.box((0.05, 0.11, 0.035), (sx * 0.15, 0, 0.012), STONE, br, bevel=0.005, name="abutment")
# wind chimes under the arch apex
ccz = CZ - Cd + Cr - 0.012
M.cyl(0.004, 0.02, (0, AY, ccz - 0.01), GOLD, t3, verts=6, bevel=0, name="chime_hook")
M.torus(0.035, 0.005, (0, AY, ccz - 0.025), GOLD, t3, seg=20, minor=6, name="chime_ring")
for k in range(6):
    a = 2 * math.pi * k / 6 + 0.3; L = 0.07 + 0.045 * ((k * 5) % 3) / 2
    px, py = 0.035 * math.cos(a), AY + 0.035 * math.sin(a)
    M.cyl(0.0015, 0.015, (px, py, ccz - 0.033), GOLD, t3, verts=4, bevel=0, name="chime_str")
    M.cyl(0.0075, L, (px, py, ccz - 0.04 - L / 2), BRONZE if k % 2 else GOLD, t3, verts=8, bevel=0.001, name="chime_tube")
M.gem_mesh(0.014, (0, AY, ccz - 0.085), GEM, t3, stretch=1.8, name="chime_clapper")
M.cyl(0.002, 0.04, (0, AY, ccz - 0.06), GOLD, t3, verts=4, bevel=0, name="clap_wire")
M.box((0.05, 0.002, 0.036), (0, AY, ccz - 0.14), GLOW, t3, bevel=0.0, name="chime_sail", rot=(0, 0, 0.3))
M.cyl(0.002, 0.04, (0, AY, ccz - 0.115), GOLD, t3, verts=4, bevel=0, name="sail_wire")
# hanging charms from arch
for ang, col in ((52, PINK), (128, CYAN)):
    th = math.radians(ang)
    px, pz = Cr * math.cos(th), CZ - Cd + Cr * math.sin(th) - 0.006
    M.cyl(0.0018, 0.07, (px, AY, pz - 0.035), GOLD, t3, verts=4, bevel=0, name="charm_str")
    M.gem_mesh(0.016, (px, AY, pz - 0.09), col, t3, stretch=1.7, name="charm")
    M.sphere(0.006, (px, AY, pz - 0.062), GOLD, t3, seg=6, name="charm_bead")
# floating lantern orbs
for i in range(7):
    a = i * 0.9 + 0.5; r = rnd.uniform(0.34, 0.5)
    orb(pol(r, a, 0.42 + 0.075 * i), t3, [LAMP, GEM, PINK, LAMP, CYAN, GEM, LAMP][i], 0.026 + 0.004 * (i % 3))

# =============== TIER 4: moon + halo, fireflies, petals, guardian cat ===============
rnd = random.Random(44)
t4 = T[4]
MZ = 0.90
M.sphere(0.085, (0, AY, MZ), MOON, t4, seg=24, name="moon")
for k, (px, py, pr) in enumerate(((0.03, 0.078, 0.02), (-0.04, 0.07, 0.014), (0.0, 0.082, 0.012))):  # craters
    pass
M.torus(0.16, 0.006, (0, AY, MZ), GOLD, t4, seg=48, minor=8, rot=(1.25, 0.15, 0.3), name="halo4_gold")
M.torus(0.18, 0.004, (0, AY, MZ), GLOW, t4, seg=48, minor=6, rot=(1.25, 0.15, 0.3), name="halo4_glow")
for k in range(6):
    a = 2 * math.pi * k / 6
    M.gem_mesh(0.012, (0.1 * math.cos(a), AY + 0.1 * math.sin(a) * 0.2, MZ + 0.1 * math.sin(a)), GEM, t4, stretch=1.9, rot=(0, a, 0), name="moon_star")
M.cyl(0.008, 0.07, (0, AY, MZ - 0.11), GOLD, t4, verts=6, bevel=0, name="moon_tether")
for i in range(26):  # fireflies
    a = rnd.uniform(0, 6.28); r = rnd.uniform(0.15, 0.6)
    M.sphere(0.0085, pol(r, a, rnd.uniform(0.2, 0.95)), FLY, t4, seg=6, name="firefly")
for i in range(46):  # drifting petals
    t = i / 46; a = t * 2 * math.pi * 2.3 + 0.5; r = 0.55 - 0.3 * abs(math.sin(t * 5)) + rnd.uniform(-0.05, 0.05)
    p = pol(r, a, 0.15 + 0.7 * t + rnd.uniform(-0.03, 0.03))
    pe = M.sphere(0.014, (0, 0, 0), PETAL, t4, scale=(1, 0.55, 0.1), seg=8, name="petal_drift")
    pe.location = p; pe.rotation_euler = (rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 6))
# guardian cat
CA = math.radians(75); cg = M.group("cat", t4); cg.location = pol(0.40, CA, PZ); cg.rotation_euler = (0, 0, CA - 0.5)
M.box((0.14, 0.14, 0.05), (0, 0, 0.025), STONE, cg, bevel=0.01, name="cat_plinth")
M.torus(0.07, 0.005, (0, 0, 0.05), GOLD, cg, seg=24, minor=6, name="cat_gold")
M.sphere(0.058, (-0.005, 0, 0.13), STONE_L, cg, scale=(0.9, 0.8, 1.3), seg=16, name="cat_body")
M.sphere(0.04, (0.025, 0, 0.1), STONE_L, cg, scale=(1.0, 1.4, 0.8), seg=10, name="cat_haunch")
for sy in (-1, 1):
    M.cyl(0.012, 0.085, (0.045, sy * 0.025, 0.095), STONE_L, cg, verts=8, bevel=0, name="cat_leg")
    M.sphere(0.014, (0.05, sy * 0.025, 0.055), STONE_L, cg, scale=(1.3, 1, 0.6), seg=8, name="cat_paw")
M.sphere(0.047, (0.02, 0, 0.225), STONE_L, cg, scale=(0.95, 1.15, 0.9), seg=16, name="cat_head")
for sy in (-1, 1):
    M.cone(0.02, 0.05, (0.0, sy * 0.032, 0.265), STONE_L, cg, verts=4, r2=0.0, rot=(-sy * 0.35, 0, 0), name="cat_ear")
    M.cone(0.011, 0.03, (0.006, sy * 0.03, 0.262), GLOW, cg, verts=4, r2=0.0, rot=(-sy * 0.35, 0, 0), name="cat_ear_in")
    M.sphere(0.0105, (0.06, sy * 0.021, 0.232), GEM, cg, scale=(0.6, 1.2, 1.0), seg=8, name="cat_eye")
M.sphere(0.006, (0.066, 0, 0.215), PINK, cg, seg=6, name="cat_nose")
M.torus(0.036, 0.006, (0.01, 0, 0.19), GOLD, cg, seg=16, minor=6, rot=(0.3, 0, 0), name="cat_collar")
M.gem_mesh(0.012, (0.045, 0, 0.178), GEM, cg, stretch=1.3, name="cat_bell")
M.gem_mesh(0.01, (0.065, 0, 0.255), GLOW, cg, stretch=1.6, name="cat_brow")
tp = [(-0.05, 0, 0.07), (-0.1, 0.01, 0.07), (-0.13, 0.05, 0.1), (-0.11, 0.09, 0.15), (-0.07, 0.09, 0.2)]
P, R = catmull(tp, [0.016, 0.014, 0.012, 0.01, 0.006], 4)
tube(P, R, STONE_L, cg, "cat_tail", verts=8)
M.gem_mesh(0.011, (-0.07, 0.09, 0.215), GEM, cg, stretch=1.6, name="tail_gem")

# =============== TIER 5: legendary ===============
rnd = random.Random(55)
t5 = T[5]
# giant crescent behind the moon, tips up
gcr, gz, gx = crescent(0.30, 0.235, 0.10, 0.045, (0, AY - 0.07, MZ + 0.04), MOON, t5, "giant_crescent", up=True, n=48)
crescent(0.30, 0.235, 0.10, 0.03, (0, AY - 0.07, MZ + 0.04), GOLD, t5, "giant_crescent_gold", up=True, n=48)[0].scale = (1.045, 1, 1.045)
for sx in (-1, 1):
    M.gem_mesh(0.03, (sx * gx, AY - 0.07, MZ + 0.04 - gz), GEM, t5, stretch=1.8, name="tip_gem")
    M.sphere(0.012, (sx * gx, AY - 0.07, MZ + 0.04 - gz + 0.05), SPARK, t5, seg=6, name="tip_spark")
# full-moon gem (faceted, around the moon)
M.gem_mesh(0.125, (0, AY, MZ), GEM, t5, stretch=1.0, name="fullmoon_gem")
M.gem_mesh(0.055, (0, AY, MZ + 0.16), GEM, t5, stretch=1.6, name="crown_gem")
M.cyl(0.015, 0.05, (0, AY, MZ + 0.12), GOLD, t5, verts=8, bevel=0, name="crown_mount", r2=0.008)
# double halos
M.torus(0.27, 0.007, (0, AY, MZ), GOLD, t5, seg=64, minor=8, rot=(math.pi / 2, 0, 0.25), name="halo5a")
M.torus(0.31, 0.006, (0, AY, MZ), GOLD, t5, seg=64, minor=8, rot=(math.pi / 2, 0, 1.4), name="halo5b")
M.torus(0.285, 0.0035, (0, AY, MZ), GLOW, t5, seg=64, minor=6, rot=(math.pi / 2, 0, 0.8), name="halo5c")
rr = M.rune_ring(0.27, 14, 0.028, 0.0, GLOW, t5)
rr.location = (0, AY, MZ); rr.rotation_euler = (math.pi / 2, 0, 0.25)
# light shaft from the well
M.cyl(0.14, 0.58, (0, 0, 0.55), SHAFT, t5, verts=32, bevel=0, r2=0.04, name="shaft")
M.cyl(0.05, 0.58, (0, 0, 0.55), SHAFT, t5, verts=16, bevel=0, r2=0.015, name="shaft_core")
# spiralling ribbons of spirit light
for rib in range(3):
    ph = rib * 2 * math.pi / 3; pts = []; rad = []; nn = 60
    for i in range(nn + 1):
        t = i / nn; a = ph + 2 * math.pi * 1.7 * t; r = 0.60 - 0.30 * t + 0.03 * math.sin(t * 20)
        pts.append(pol(r, a, 0.14 + 0.92 * t))
        rad.append(0.0075 * min(1, t * 8) * min(1, (1 - t) * 6 + 0.1))
    tube(pts, rad, [GLOW, GEM, PINK][rib], t5, "ribbon", verts=6, ell=2.2)
    for j in range(7):
        t = (j + 1) / 8; a = ph + 2 * math.pi * 1.7 * t; r = 0.60 - 0.30 * t
        M.gem_mesh(0.016, pol(r, a, 0.14 + 0.92 * t), SPARK, t5, stretch=2.2, rot=(0, 0.3, a), name="ribbon_spark")
# ring of lanterns
RZ = 0.62; RR = 0.64
M.torus(RR, 0.005, (0, 0, RZ), GOLD, t5, seg=80, minor=6, name="lantern_ring")
cols = [LAMP, PINK, GEM, LAMP, CYAN, LAMP, VIOLET, GEM, LAMP, PINK]
for i in range(10):
    a = 2 * math.pi * i / 10 + 0.15
    p = pol(RR, a, RZ - 0.085)
    M.cyl(0.0015, 0.05, (p[0], p[1], RZ - 0.025), GOLD, t5, verts=4, bevel=0, name="ring_str")
    orb(p, t5, cols[i], 0.032, "ring_lantern")
# sparks
for i in range(46):
    a = rnd.uniform(0, 6.28); r = rnd.uniform(0.1, 0.58)
    M.gem_mesh(rnd.uniform(0.008, 0.016), pol(r, a, rnd.uniform(0.12, 1.12)), SPARK, t5, stretch=2.6,
               rot=(rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)), name="spark")
# glowing rune ring on the base, golden inlay
rr2 = M.rune_ring(0.535, 18, 0.03, PZ + 0.01, GLOW, t5, tilt=-math.pi / 2)

# ---------- finish ----------
for o in bpy.context.scene.objects:
    if o.type == 'MESH': o.rotation_mode = 'XYZ'
mx = os.environ.get("TIER_MAX")
if mx:
    mx = int(mx)
    kill = set()
    for o in bpy.data.objects:
        p = o
        while p:
            if p in [T[i] for i in range(mx + 1, 6)] and o != p: kill.add(o); break
            p = p.parent
    for o in kill: bpy.data.objects.remove(o)
    M.render_preview("dbg_life_%d" % mx, views=((35, 12), (215, 12)), dist=3.1, target_z=0.6, res=800)
    print("DBG tris", M.tri_count())
else:
    M.finish(NAME, dist=3.1, target_z=0.6)
