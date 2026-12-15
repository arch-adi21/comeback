"""DELLIGEN MONUMENT: "The Arcane Tree". Stone-and-gold tree on a round plinth, teal gem leaves. 5 tiers.
Debug: TIER_MAX=n env renders only tiers<=n to previews/dbg_orbit_<n>_*.png (no export)."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import mystic as M

NAME = "monument_orbit"
M.reset()
root = M.group(NAME)
T = {i: M.group("tier%d" % i, root) for i in range(1, 6)}
STONE, STONE_L, GOLD = M.stone(), M.stone_light(), M.gold()
BARK = M.mat("Bark", (0.17, 0.14, 0.16), 0.0, 0.8)
GEM, GLOW = M.gem("orbit", 0.8), M.glow("orbit", 1.2)
TEAL = (0.05, 0.62, 0.58)
LEAF = M.mat("LeafTeal", (0.02, 0.40, 0.38), 0.0, 0.15, emit=(0.06, 0.72, 0.68), emit_strength=0.5)
GLOWS = M.mat("GlowSoft", TEAL, 0.0, 0.5, emit=(0.1, 0.8, 0.75), emit_strength=0.9)
GLOWR = M.mat("GlowRoot", (0.04, 0.5, 0.47), 0.0, 0.6, emit=(0.1, 0.8, 0.75), emit_strength=0.75)
CRYST = M.mat("Crystal", (0.03, 0.42, 0.40), 0.0, 0.1, emit=(0.07, 0.7, 0.66), emit_strength=0.6, alpha=0.95)
CROWN = M.mat("CrownGem", (0.06, 0.75, 0.72), 0.0, 0.05, emit=(0.08, 0.9, 0.85), emit_strength=1.5)
WATER = M.mat("Water", TEAL, 0.0, 0.3, emit=(0.1, 0.85, 0.8), emit_strength=1.3, alpha=0.7)
S, OZ = 0.80, 0.32   # whole monument scale and lift (underside hangs to z=0)
rnd = random.Random(7)
PZ = 0.14           # plinth top
H = 0.58            # trunk height


def tube(pts, radii, mat, parent, name="tube", verts=8, twist=0.0, ell=1.0):
    """Swept tube along pts with per-point radii; elliptical, twisting cross-section gives a gnarled look."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tans = []
    for i in range(n):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, n - 1)]
        tans.append((b - a).normalized())
    ref = min(((1, 0, 0), (0, 1, 0), (0, 0, 1)), key=lambda r: abs(Vector(r).dot(tans[0])))
    ref = Vector(ref)
    bm = bmesh.new(); rings = []
    for i in range(n):
        t = tans[i]
        nn = (ref - t * ref.dot(t)).normalized(); bb = t.cross(nn)
        ring = []
        for k in range(verts):
            ph = 2 * math.pi * k / verts + twist * i
            ring.append(bm.verts.new(pts[i] + nn * math.cos(ph) * radii[i] * ell + bb * math.sin(ph) * radii[i] / ell))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(verts):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % verts], rings[i + 1][(k + 1) % verts], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    o.parent = parent
    return o


def catmull(pts, radii, sub=4):
    P, R = [], []
    n = len(pts)
    for i in range(n - 1):
        p0 = Vector(pts[max(i - 1, 0)]); p1 = Vector(pts[i]); p2 = Vector(pts[i + 1]); p3 = Vector(pts[min(i + 2, n - 1)])
        for s in range(sub):
            u = s / sub
            P.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
            R.append(radii[i] * (1 - u) + radii[i + 1] * u)
    P.append(Vector(pts[-1])); R.append(radii[-1])
    return P, R


# ---- trunk path ----
def TR(t): return 0.062 * (1 - 0.68 * t) + 0.014 + 0.004 * math.sin(t * 17)
def TC(t):
    k = 0.05 * t
    return Vector((k * math.sin(6.0 * t + 0.4), k * math.cos(6.0 * t + 0.4) - 0.0, PZ + H * t))
def trunk_seg(t0, t1, parent, mat=BARK, grow=0.0, name="trunk", twist_k=0.35, n=None):
    n = n or max(4, int((t1 - t0) * 34))
    ts = [t0 + (t1 - t0) * i / n for i in range(n + 1)]
    return tube([TC(t) for t in ts], [TR(t) + grow for t in ts], mat, parent, name, verts=8, twist=twist_k, ell=1.18)
def twist_off(t0, t1):  # keep ring phase continuous between trunk segments
    pass


def orient(d): return d.normalized().to_track_quat('Z', 'Y').to_euler()

def leaf(p, d, parent, size=0.034, stretch=1.9, glowy=False):
    return M.gem_mesh(size, p + d.normalized() * size * stretch * 0.9, GLOWS if glowy else LEAF, parent, stretch=stretch,
                      rot=orient(d), name="leaf")

def cluster(tip, d, n, parent, spread=0.7, size=0.034):
    for i in range(n):
        a = rnd.uniform(0, 6.28)
        side = Vector((math.cos(a), math.sin(a), rnd.uniform(-0.1, 0.5)))
        dd = d.normalized() + side * spread
        leaf(tip, dd, parent, size * rnd.uniform(0.85, 1.2), glowy=(i % 4 == 3))

TIPS = []
def branch(parent, t, az, L, lift, nleaf, rad=0.6, size=0.034, droop=0.0, leaves=True, tipscale=1.0, fil=True):
    c = TC(t); out = Vector((math.cos(az), math.sin(az), 0))
    side = Vector((-math.sin(az), math.cos(az), 0))
    pts = [c, c + out * 0.35 * L + Vector((0, 0, 0.30 * lift)) + side * 0.05 * L,
           c + out * 0.7 * L + Vector((0, 0, 0.55 * lift - droop)) - side * 0.06 * L,
           c + out * L + Vector((0, 0, lift))]
    r0 = TR(t) * rad
    P, R = catmull(pts, [r0, r0 * 0.7, r0 * 0.45, 0.009], 4)
    tube(P, R, BARK, parent, "branch", verts=6, twist=0.3)
    if fil:
        for fi in (6, 9, 12):
            if fi + 1 < len(P):
                dd = (P[fi + 1] - P[fi - 1])
                M.torus(R[fi] * 1.35, 0.0045, tuple(P[fi]), GOLD, parent, rot=orient(dd), seg=14, minor=5, name="fil")
        fi = 10
        M.sphere(0.011, tuple(P[fi] + Vector((0, 0, R[fi] * 1.3))), GOLD, parent, seg=6, name="fil_bead")
    tip = pts[-1]; d = (pts[-1] - pts[-2]) + Vector((0, 0, 0.25))
    TIPS.append((tip, d))
    if leaves: cluster(tip, d, nleaf, parent, size=size)
    return tip


# ---- plinth (tier1) ----
t1 = T[1]
M.cyl(0.50, 0.08, (0, 0, 0.04), STONE, t1, verts=40, bevel=0.012, name="plinth_base")
M.cyl(0.43, 0.07, (0, 0, 0.115), STONE_L, t1, verts=40, bevel=0.01, name="plinth_top")
M.torus(0.44, 0.012, (0, 0, 0.152), GOLD, t1, seg=48, minor=8, name="plinth_gold")
M.torus(0.50, 0.010, (0, 0, 0.075), GOLD, t1, seg=48, minor=8, name="plinth_gold2")
# little ground mounds / stones round the trunk
for i, a in enumerate((0.5, 2.3, 4.1)):
    M.sphere(0.04, (0.2 * math.cos(a), 0.2 * math.sin(a), PZ + 0.005), STONE, t1, scale=(1.3, 1, 0.6), seg=10, name="pebble")

def root(parent, az, length=0.33, r=0.032, mat=STONE_L, rise=0.0, thin=False, z0=PZ):
    out = Vector((math.cos(az), math.sin(az), 0)); side = Vector((-out.y, out.x, 0))
    pts = [Vector((0, 0, PZ + 0.06)), out * 0.05 + Vector((0, 0, PZ + 0.025)),
           out * length * 0.35 + side * 0.07 * length + Vector((0, 0, z0 + 0.016 + rise)),
           out * length * 0.7 - side * 0.06 * length + Vector((0, 0, z0 + 0.012 + rise)),
           out * length + Vector((0, 0, z0 + 0.008 + rise))]
    P, R = catmull(pts, [r * 1.8, r * 1.3, r * 1.0, r * 0.8, r * (0.7 if thin else 0.4)], 5)
    tube(P, R, mat, parent, "root", verts=6)

root(t1, 0.9, 0.36); root(t1, 2.7, 0.30); root(t1, 4.6, 0.34, r=0.028)

# trunk tier1
TA, TB, TCt = 0.0, 0.5, 0.74
trunk_seg(0.0, TB, t1, name="trunk1")
# flared base
M.cyl(0.095, 0.05, (TC(0).x, TC(0).y, PZ + 0.02), BARK, t1, verts=8, bevel=0, r2=0.07, name="flare")
branch(t1, 0.30, 2.2, 0.25, 0.13, 2, size=0.04, fil=False)
branch(t1, 0.38, 5.3, 0.23, 0.11, 2, size=0.04, fil=False)
tip = TC(TB)
for a in (0.0, 2.1, 4.2):
    d = Vector((math.cos(a) * 0.9, math.sin(a) * 0.9, 1.0))
    leaf(tip - Vector((0, 0, 0.005)), d, t1, 0.042, 2.0, glowy=(a == 0.0))
# 2*2 + 3 = 7 leaves

# ---- tier2 ----
t2 = T[2]
trunk_seg(TB, TCt, t2, name="trunk2")
for tt in (0.20, 0.5):
    c = TC(tt)
    M.torus(TR(tt) * 1.12, 0.009, (c.x, c.y, c.z), GOLD, t2, rot=(0.05, 0.03, 0), seg=24, minor=8, name="band")
branch(t2, 0.52, 1.4, 0.24, 0.16, 5)
branch(t2, 0.60, 4.5, 0.24, 0.14, 5)
for a in (0.7, 2.0, 3.1, 4.9):  # plinth runes
    M.rune(int(a * 10), 0.04, (0.345 * math.cos(a + 0.4), 0.345 * math.sin(a + 0.4), PZ + 0.004), GLOW, t2,
           rot=(0, 0, a + 0.4 + math.pi / 2), name="floor_rune")
for a in (0.7 + 2.5, 5.6):
    pass
tip = TC(TCt)
for a in (0.4, 2.5, 4.6):
    d = Vector((math.cos(a) * 0.9, math.sin(a) * 0.9, 1.0))
    leaf(tip - Vector((0, 0, 0.005)), d, t2, 0.04, 2.0)

# ---- tier3 ----
t3 = T[3]
trunk_seg(TCt, 1.0, t3, name="trunk3")
for k, (tt, az, L, lift) in enumerate([(0.35, 2.2, 0.26, 0.15), (0.45, 5.4, 0.28, 0.17), (0.68, 0.9, 0.30, 0.18),
                                       (0.75, 3.7, 0.30, 0.17), (0.86, 5.9, 0.26, 0.07), (0.88, 2.6, 0.26, 0.07)]):
    branch(t3, tt, az, L, lift, 6)
tip = TC(1.0)
for a in (0.2, 1.7, 3.2, 4.7):
    d = Vector((math.cos(a) * 1.2, math.sin(a) * 1.2, 0.5))
    leaf(tip - Vector((0, 0, 0.03)), d, t3, 0.038, 2.0, glowy=(a > 4))
for az in (1.8, 3.6, 5.5):
    root(t3, az, 0.38, r=0.026, mat=GOLD, rise=0.004)
for i in range(6):  # floating seed gems
    a = i * 1.05 + 0.3; r = 0.34 + 0.09 * (i % 2)
    M.gem_mesh(0.026, (r * math.cos(a), r * math.sin(a), 0.33 + 0.1 * i), GEM, t3, stretch=1.5, rot=(0.3 * i, 0.2, a), name="seed")

# ---- tier4 ----
t4 = T[4]
# thick carved sleeve over lower trunk
ts = [0.0 + 0.62 * i / 22 for i in range(23)]
def sl(t): return 0.024 * min(1.0, math.sin(math.pi * min(1, t / 0.62)) * 2.2) ** 0.7 if t > 0 else 0.0
tube([TC(t) for t in ts], [TR(t) + 0.004 + sl(t) for t in ts], STONE_L, t4, "sleeve", verts=8, twist=0.35, ell=1.18)
for i in range(15):  # glowing rune spiral
    t = 0.07 + i * 0.034; a = i * 0.95 + 0.5
    c = TC(t); rr = TR(t) + 0.004 + sl(t) + 0.002
    M.rune(i * 5 + 1, 0.026, (c.x + math.cos(a) * rr, c.y + math.sin(a) * rr, c.z), GLOW, t4,
           rot=(math.pi / 2, 0, a + math.pi / 2), name="spiral_rune")
for k, (tt, az, L, lift) in enumerate([(0.55, 0.0, 0.40, 0.14), (0.62, 1.6, 0.42, 0.15), (0.7, 3.2, 0.42, 0.14),
                                       (0.78, 4.7, 0.42, 0.13), (0.82, 1.0, 0.38, 0.09), (0.84, 3.9, 0.38, 0.09)]):
    tip = branch(t4, tt, az, L, lift, 7, size=0.036)
    # hanging gem fruit
    out = Vector((math.cos(az), math.sin(az), 0))
    hp = TC(tt) + out * L * 0.8 + Vector((0, 0, lift * 0.75))
    M.cyl(0.003, 0.07, (hp.x, hp.y, hp.z - 0.035), GOLD, t4, verts=6, bevel=0, name="wire")
    M.gem_mesh(0.03, (hp.x, hp.y, hp.z - 0.095), GEM, t4, stretch=1.35, rot=(0, 0, az), name="fruit")
for i in range(10):  # fireflies
    a = i * 0.63; r = 0.30 + 0.17 * ((i * 7) % 5) / 4
    M.sphere(0.011, (r * math.cos(a), r * math.sin(a), 0.38 + 0.065 * i), GLOW, t4, seg=8, name="firefly")

# ---- tier5 ----
t5 = T[5]
top = TC(1.0)
# collar + crown gem (tall, bright, ringed)
M.cyl(0.045, 0.03, (top.x, top.y, top.z + 0.005), GOLD, t5, verts=10, bevel=0.004, name="crown_collar", r2=0.03)
for k in range(6):
    a = k * 2 * math.pi / 6
    M.cone(0.012, 0.09, (top.x + 0.036 * math.cos(a), top.y + 0.036 * math.sin(a), top.z + 0.055), GOLD, t5, verts=6,
           r2=0.004, rot=(0.4 * math.sin(a), -0.4 * math.cos(a), 0), name="prong")
cg = (top.x, top.y, top.z + 0.17)
M.gem_mesh(0.10, cg, CROWN, t5, stretch=2.0, rot=(0, 0, 0.3), name="crown_gem")
M.torus(0.15, 0.008, (cg[0], cg[1], cg[2] - 0.02), GOLD, t5, seg=40, minor=8, name="crown_ring")
for k in range(6):
    a = k * math.pi / 3 + 0.3
    M.gem_mesh(0.026, (cg[0] + 0.15 * math.cos(a), cg[1] + 0.15 * math.sin(a), cg[2] - 0.02), CROWN, t5, stretch=1.5, name="crown_bead")
# golden branch tips
for p, d in TIPS:
    dd = d.normalized()
    M.sphere(0.014, p + dd * 0.004, GOLD, t5, seg=8, name="gold_tip")
    M.cone(0.011, 0.04, tuple(p - dd * 0.01), GOLD, t5, verts=8, r2=0.006, rot=orient(dd), name="gold_cap")
# halo ring of runes
hz = top.z + 0.42
M.torus(0.24, 0.008, (top.x, top.y, hz), GOLD, t5, seg=64, minor=8, name="halo")
ring = M.rune_ring(0.24, 12, 0.034, 0.0, GLOW, t5)
ring.location = (top.x, top.y, hz)
# glowing roots spreading over plinth
for az in (0.0, 1.25, 2.0, 3.2, 3.95, 5.2):
    root(t5, az, 0.40, r=0.026, mat=GLOWR, rise=0.004, thin=True)
for a in (1.1, 2.9, 4.4):
    M.sphere(0.02, (0.39 * math.cos(a), 0.39 * math.sin(a), PZ + 0.02), GLOW, t5, seg=8, name="root_bud")

# =================== WORLD-TREE SET PIECE (v2) ===================
DEPTH = 0.26
def isl(az, v, noise=0.0):
    r = 0.50 * (1 - 0.88 * v ** 1.3) * (1 + noise)
    return Vector((r * math.cos(az), r * math.sin(az), -DEPTH * v))

def island(parent):
    NA, vs = 16, [0, 0.14, 0.3, 0.46, 0.62, 0.78, 0.92, 1.0]
    bm = bmesh.new(); rings = []
    for j, v in enumerate(vs):
        ring = []
        for k in range(NA):
            nz = 0.0 if j == 0 else rnd.uniform(-0.09, 0.09)
            p = isl(2 * math.pi * k / NA, v, nz)
            if 0 < j < len(vs) - 1: p.z += rnd.uniform(-0.02, 0.02)
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for j in range(len(vs) - 1):
        for k in range(NA):
            bm.faces.new((rings[j][k], rings[j][(k + 1) % NA], rings[j + 1][(k + 1) % NA], rings[j + 1][k]))
    bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("island"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("island_rock", me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(STONE); o.parent = parent
    return o

def crack(parent, az0, mat=GLOWS):
    pts = []; az = az0
    for i in range(7):
        v = 0.06 + i * 0.12; az += rnd.uniform(-0.18, 0.18)
        q = isl(az, v) * 1.045; q.z -= 0.004
        pts.append(q)
    P, R = catmull(pts, [0.006, 0.007, 0.005, 0.007, 0.005, 0.006, 0.004], 2)
    tube(P, R, mat, parent, "crack", verts=4)

def hang_root(parent, az, v, depth, crystal=0.05, glow=True):
    a = isl(az, v) * 0.92
    pts = [a, a + Vector((math.cos(az) * 0.01, math.sin(az) * 0.01, -depth * 0.3)),
           a + Vector((math.cos(az + 0.6) * 0.035, math.sin(az + 0.6) * 0.035, -depth * 0.65)),
           a + Vector((math.cos(az) * 0.01, math.sin(az) * 0.02, -depth))]
    P, R = catmull(pts, [0.02, 0.014, 0.01, 0.005], 4)
    tube(P, R, BARK, parent, "hang_root", verts=6)
    if crystal:
        M.gem_mesh(crystal, (pts[-1].x, pts[-1].y, pts[-1].z - crystal * 1.4), CRYST, parent, stretch=1.9, rot=(math.pi, 0, az), name="under_crystal")

def mushroom(parent, x, y, sc=1.0, z=PZ, mat=GLOW):
    M.cyl(0.008 * sc, 0.05 * sc, (x, y, z + 0.025 * sc), STONE_L, parent, verts=6, bevel=0, name="stem")
    M.sphere(0.028 * sc, (x, y, z + 0.052 * sc), mat, parent, scale=(1, 1, 0.55), seg=10, name="cap")

def lantern(parent, x, y):
    M.cyl(0.006, 0.12, (x, y, PZ + 0.06), GOLD, parent, verts=6, bevel=0, name="lamp_post")
    M.sphere(0.022, (x, y, PZ + 0.145), GLOW, parent, seg=10, name="lamp_glow")
    M.torus(0.026, 0.004, (x, y, PZ + 0.145), GOLD, parent, seg=14, minor=5, name="lamp_ring")
    M.cone(0.03, 0.025, (x, y, PZ + 0.178), GOLD, parent, verts=8, r2=0.004, name="lamp_cap")

def waterfall(parent, az, runes=True):
    c, sn = math.cos(az), math.sin(az)
    # stone spout slab on the rim
    M.box((0.07, 0.13, 0.05), (0.47 * c, 0.47 * sn, PZ + 0.02), STONE_L, parent, rot=(0, 0, az), name="spout")
    M.box((0.05, 0.11, 0.012), (0.485 * c, 0.485 * sn, PZ + 0.05), GOLD, parent, rot=(0, 0, az), name="spout_gold", bevel=0.003)
    # falling sheet of light (long, past the island underside)
    M.box((0.012, 0.085, 0.60), (0.53 * c, 0.53 * sn, PZ - 0.26), WATER, parent, rot=(0, 0, az), name="fall", bevel=0)
    M.box((0.006, 0.05, 0.58), (0.535 * c, 0.535 * sn, PZ - 0.27), GLOWS, parent, rot=(0, 0, az), name="fall_core", bevel=0)
    # carved rune posts either side
    for sd in (-1, 1):
        px, py = 0.51 * c - sd * 0.075 * sn, 0.51 * sn + sd * 0.075 * c
        M.box((0.03, 0.03, 0.10), (px, py, PZ + 0.05), STONE_L, parent, rot=(0, 0, az), name="fall_post")
        M.rune(int(az * 10) + sd, 0.022, (px + 0.017 * c, py + 0.017 * sn, PZ + 0.05), GLOW, parent,
               rot=(math.pi / 2, 0, az + math.pi / 2), name="post_rune")
    for k in range(4):   # drops / splash motes
        M.sphere(0.011, (0.57 * c + rnd.uniform(-.03, .03) * -sn, 0.57 * sn + rnd.uniform(-.03, .03) * c,
                         PZ - 0.55 + k * 0.05), WATER, parent, seg=6, name="mote")

# ---- tier1 additions ----
island(t1)
for a in (0.6, 2.4, 4.0, 5.5): crack(t1, a)
hang_root(t1, 0.4, 0.5, 0.17, 0.045); hang_root(t1, 2.5, 0.6, 0.15, 0.04); hang_root(t1, 4.4, 0.55, 0.18, 0.05)
M.gem_mesh(0.06, (0, 0, -DEPTH - 0.05), CRYST, t1, stretch=2.0, rot=(math.pi, 0, 0.4), name="under_main")
for i, (rr, a) in enumerate([(0.17, 0.2), (0.26, 5.9), (0.33, 5.3), (0.39, 4.7)]):   # stepping stones
    M.cyl(0.05 - 0.004 * i, 0.012, (rr * math.cos(a), rr * math.sin(a), PZ + 0.006), STONE, t1, verts=7, bevel=0.003, name="step")
mushroom(t1, 0.28, -0.2, 1.0); mushroom(t1, 0.31, -0.17, 0.7); mushroom(t1, -0.3, 0.22, 0.9)

# ---- tier2 additions ----
waterfall(t2, 2.2)
lantern(t2, 0.30, -0.30); lantern(t2, -0.28, 0.33)
for (x, y, sc) in [(-0.33, -0.15, 1.1), (-0.35, -0.11, 0.7), (0.10, 0.37, 0.9), (-0.12, -0.36, 1.0), (0.38, 0.1, 0.7)]:
    mushroom(t2, x, y, sc)
hang_root(t2, 1.2, 0.4, 0.22, 0.05); hang_root(t2, 3.4, 0.45, 0.20, 0.05); hang_root(t2, 5.0, 0.35, 0.16, 0.04)
crack(t2, 1.3); crack(t2, 3.2)

# ---- tier3 additions ----
def ribbon(parent, t0, t1_, turns, r0, r1, phase, rad=0.006, mat=GLOWS, n=46):
    pts = []
    for i in range(n + 1):
        u = i / n; t = t0 + (t1_ - t0) * u
        c = TC(t); rr = TR(t) + r0 + (r1 - r0) * u; a = phase + turns * 2 * math.pi * u
        pts.append(Vector((c.x + rr * math.cos(a), c.y + rr * math.sin(a), c.z + 0.04 * math.sin(a * 2))))
    tube(pts, [rad * (0.3 + 0.7 * math.sin(math.pi * i / n)) for i in range(n + 1)], mat, parent, "ribbon", verts=5)
ribbon(t3, 0.04, 0.95, 2.6, 0.035, 0.09, 0.0)
for (a, b) in [(0, 4), (4, 10)]:
    pass
for i, (tp, d) in enumerate(TIPS[:10]):   # hanging gem vines
    base = tp + d.normalized() * -0.04
    L = 0.14 + 0.06 * (i % 3)
    pts = [base, base + Vector((0.012, 0, -L * 0.3)), base + Vector((-0.012, 0.01, -L * 0.65)), base + Vector((0.006, 0, -L))]
    P, R = catmull(pts, [0.005, 0.0045, 0.004, 0.003], 3)
    tube(P, R, GOLD if i % 2 else BARK, t3, "vine", verts=5)
    M.gem_mesh(0.016, (pts[1].x, pts[1].y, pts[1].z), CRYST, t3, stretch=1.4, name="vine_gem")
    M.gem_mesh(0.022, (pts[3].x, pts[3].y, pts[3].z - 0.03), GEM, t3, stretch=1.5, rot=(math.pi, 0, 0), name="vine_gem_end")
for a in (0.0, 1.4, 2.8, 4.2, 5.6):
    hang_root(t3, a + 0.3, 0.3 + 0.1 * (int(a) % 3), 0.28, 0.06)
for k, (rr, a, z) in enumerate([(0.62, 0.8, 0.12), (0.66, 3.0, 0.02), (0.6, 5.0, 0.2)]):   # floating stones
    M.sphere(0.06 - 0.008 * k, (rr * math.cos(a), rr * math.sin(a), z), STONE, t3, scale=(1.3, 1.1, 0.7), seg=8, name="float_stone")
    M.torus(0.05 - 0.006 * k, 0.005, (rr * math.cos(a), rr * math.sin(a), z + 0.01), GOLD, t3, seg=16, minor=5, name="float_ring")
    M.gem_mesh(0.022, (rr * math.cos(a), rr * math.sin(a), z + 0.06), GEM, t3, stretch=1.7, name="float_gem")
mushroom(t3, 0.33, 0.20, 1.3); mushroom(t3, -0.38, -0.05, 1.2); mushroom(t3, 0.04, -0.40, 1.1)
waterfall(t3, 5.3)

# ---- tier4 additions ----
ribbon(t4, 0.05, 0.9, 3.0, 0.05, 0.16, math.pi, rad=0.007)
for i, (tp, d) in enumerate(TIPS[10:16]):
    base = tp + d.normalized() * -0.04
    L = 0.2
    pts = [base, base + Vector((0.015, 0, -L * 0.3)), base + Vector((-0.015, 0.012, -L * 0.65)), base + Vector((0.008, 0, -L))]
    P, R = catmull(pts, [0.005, 0.0045, 0.004, 0.003], 3)
    tube(P, R, GOLD, t4, "vine", verts=5)
    M.gem_mesh(0.03, (pts[3].x, pts[3].y, pts[3].z - 0.04), CRYST, t4, stretch=1.5, rot=(math.pi, 0, 0), name="vine_fruit")
for k in range(5):   # big crystal cluster beneath
    a = k * 0.9
    M.gem_mesh(0.045 + 0.012 * (k % 3), (0.07 * math.cos(a), 0.07 * math.sin(a), -DEPTH - 0.04 - 0.03 * (k % 2)), CRYST, t4,
               stretch=2.2, rot=(math.pi + 0.35 * math.cos(a), 0.35 * math.sin(a), 0), name="cluster")
for k, a in enumerate((0.6, 1.9, 3.1, 4.4, 5.7)):   # gold-banded mushroom ring near the rim
    mushroom(t4, 0.41 * math.cos(a), 0.41 * math.sin(a), 0.8 + 0.1 * (k % 2))
for i in range(8):
    a = i * 0.8 + 0.3; r_ = 0.28 + 0.2 * ((i * 3) % 4) / 3
    M.sphere(0.011, (r_ * math.cos(a), r_ * math.sin(a), 0.25 + 0.08 * i), GLOW, t4, seg=8, name="firefly")

# ---- tier5 additions ----
M.torus(0.30, 0.006, (top.x, top.y, top.z + 0.2), GOLD, t5, rot=(0.5, 0, 0.3), seg=56, minor=6, name="orbit_ring")
for k in range(8):
    a = k * math.pi / 4
    q = Vector((0.30 * math.cos(a), 0.30 * math.sin(a), 0))
    # bead on the tilted ring (rotate about X by 0.5, then Z by 0.3)
    x, y, z = q.x, q.y * math.cos(0.5), q.y * math.sin(0.5)
    xr, yr = x * math.cos(0.3) - y * math.sin(0.3), x * math.sin(0.3) + y * math.cos(0.3)
    M.gem_mesh(0.02, (top.x + xr, top.y + yr, top.z + 0.2 + z), CROWN, t5, stretch=1.4, name="orbit_bead")
for k in range(5):   # royal floating rock shards
    a = k * 1.256 + 0.4
    M.gem_mesh(0.035, (0.66 * math.cos(a), 0.66 * math.sin(a), 0.38 + 0.12 * k), STONE_L, t5, stretch=1.8, rot=(0.4, 0.3, a), name="shard")
    M.gem_mesh(0.016, (0.66 * math.cos(a), 0.66 * math.sin(a), 0.38 + 0.12 * k + 0.09), CROWN, t5, stretch=1.5, name="shard_gem")
for a in (0.0, 1.57, 3.14, 4.71):   # glowing crack-roots hanging under the island
    hang_root(t5, a + 0.8, 0.2, 0.30, 0.07)
ribbon(t5, 0.1, 1.0, 3.4, 0.06, 0.22, 2.0, rad=0.008)
for tr in T.values():
    tr.scale = (S, S, S); tr.location = (0, 0, OZ)

# ---------- finish ----------
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        o.rotation_mode = 'XYZ'
mx = os.environ.get("TIER_MAX")
if mx:
    mx = int(mx)
    for i in range(mx + 1, 6):
        for o in list(bpy.data.objects):
            p = o
            while p and p != T[i]: p = p.parent
            if p == T[i] and o != T[i]: bpy.data.objects.remove(o)
    M.render_preview("dbg_orbit_%d" % mx, views=((35, 12), (125, 12)), dist=3.1, target_z=0.6, res=700)
    print("DBG tris", M.tri_count())
else:
    M.finish(NAME, dist=3.1, target_z=0.6)
