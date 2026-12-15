"""WORK MONUMENT: "The Clockwork Citadel". Stone-and-gold clock tower, real toothed gears, glowing blue clock faces,
pendulum, floating gear rings, banners, armillary, pocket-watch crown. 5 tiers.
Debug: TIER_MAX=n env renders only tiers<=n to previews/dbg_work_<n>_*.png (no export)."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import mystic as M

NAME = "monument_work"
M.reset()
root = M.group(NAME)
T = {i: M.group("tier%d" % i, root) for i in range(1, 6)}
STONE, STONE_L, GOLD, BRONZE = M.stone(), M.stone_light(), M.gold(), M.bronze()
GEM, GLOW = M.gem("work"), M.glow("work")
BRIGHT = M.glow("work", 1.5)
BEAM = M.mat("Beam_work", M.WORLD_COLORS["work"], 0.0, 0.5, emit=M.WORLD_COLORS["work"], emit_strength=1.2, alpha=0.20)
BANNER = M.cloth((0.07, 0.15, 0.62))
rnd = random.Random(11)
PZ = 0.14
PI = math.pi


# ---------- helpers ----------
def mkobj(bm, name, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    for p in me.polygons: p.use_smooth = smooth
    o.location = loc; o.rotation_euler = rot
    if parent: o.parent = parent
    return o


def gear(R, teeth, thick, mat, parent, loc, rot=(0, 0, 0), hole=0.6, spokes=3, hub=0.2, name="gear", phase=0.0):
    """Real toothed gear in the XY plane (axis Z): toothed rim, inner ring, spokes, hub."""
    bm = bmesh.new()
    N = teeth * 4; w = 2 * PI / teeth; h = thick / 2
    prof = []
    for t in range(teeth):
        a0 = phase + t * w
        for f, rr in ((0.0, 0.84), (0.16, 1.0), (0.46, 1.0), (0.62, 0.84)):
            prof.append((a0 + f * w, rr * R))
    ri = R * hole
    to, bo, ti, bi = [], [], [], []
    for a, r in prof:
        c, s = math.cos(a), math.sin(a)
        to.append(bm.verts.new((c * r, s * r, h))); bo.append(bm.verts.new((c * r, s * r, -h)))
        ti.append(bm.verts.new((c * ri, s * ri, h))); bi.append(bm.verts.new((c * ri, s * ri, -h)))
    for i in range(N):
        j = (i + 1) % N
        bm.faces.new((to[i], to[j], ti[j], ti[i]))
        bm.faces.new((bi[i], bi[j], bo[j], bo[i]))
        bm.faces.new((bo[i], bo[j], to[j], to[i]))
        bm.faces.new((ti[i], ti[j], bi[j], bi[i]))
    for k in range(spokes):
        a = PI * k / spokes
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Rotation(a, 4, 'Z') @ Matrix.Diagonal((ri * 2.02, R * 0.085, thick * 0.7, 1)))
    if hub > 0:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=R * hub, radius2=R * hub, depth=thick * 1.5)
    return mkobj(bm, name, mat, parent, loc, rot)


def prism(wy, hz, lx, mat, parent, loc, name="roof"):
    """Gable roof: triangle in YZ extruded along X, base at z=0."""
    bm = bmesh.new()
    a = [bm.verts.new((-lx / 2, -wy / 2, 0)), bm.verts.new((-lx / 2, wy / 2, 0)), bm.verts.new((-lx / 2, 0, hz))]
    b = [bm.verts.new((lx / 2, -wy / 2, 0)), bm.verts.new((lx / 2, wy / 2, 0)), bm.verts.new((lx / 2, 0, hz))]
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((a[i], a[j], b[j], b[i]))
    return mkobj(bm, name, mat, parent, loc)


def fragment(r0, r1, a0, a1, thick, mat, parent, loc, rot, seed):
    r = random.Random(seed)
    bm = bmesh.new()
    n = 5
    pts = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n; rr = r1 * (1 + r.uniform(-0.05, 0.05)); pts.append((math.cos(a) * rr, math.sin(a) * rr))
    for i in range(n + 1):
        a = a1 + (a0 - a1) * i / n; rr = r0 * (1 + r.uniform(-0.08, 0.08)); pts.append((math.cos(a) * rr, math.sin(a) * rr))
    top = [bm.verts.new((x, y, thick / 2)) for x, y in pts]
    bot = [bm.verts.new((x, y, -thick / 2)) for x, y in pts]
    bm.faces.new(top); bm.faces.new(bot[::-1])
    L = len(pts)
    for i in range(L):
        j = (i + 1) % L
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    return mkobj(bm, "fragment", mat, parent, loc, rot)


def frame(parent, loc, side, name="face"):
    e = M.group(name, parent); e.location = loc
    mx = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))) if side > 0 else Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0)))
    e.rotation_euler = mx.to_euler()
    return e


def orient(d): return Vector(d).normalized().to_track_quat('Z', 'Y').to_euler()


def beam(p0, p1, r, mat, parent, name="beam"):
    p0 = Vector(p0); p1 = Vector(p1); d = p1 - p0
    M.cyl(r, d.length, tuple((p0 + p1) / 2), mat, parent, verts=8, bevel=0, r2=r * 0.35, rot=tuple(orient(d)), name=name)


# =================== TIER 1 ===================
t1 = T[1]
M.cyl(0.50, 0.08, (0, 0, 0.04), STONE, t1, verts=40, bevel=0.012, name="plinth_base")
M.cyl(0.43, 0.07, (0, 0, 0.115), STONE_L, t1, verts=40, bevel=0.01, name="plinth_top")
M.torus(0.44, 0.012, (0, 0, 0.152), GOLD, t1, seg=48, minor=8, name="plinth_gold")
M.torus(0.50, 0.010, (0, 0, 0.075), GOLD, t1, seg=48, minor=8, name="plinth_gold2")
# tower body
M.box((0.36, 0.36, 0.10), (0, 0, PZ + 0.05), STONE, t1, bevel=0.008, name="tower_foot")
M.box((0.30, 0.30, 0.22), (0, 0, PZ + 0.20), STONE_L, t1, bevel=0.008, name="tower_shaft")
M.box((0.33, 0.33, 0.02), (0, 0, 0.455), GOLD, t1, bevel=0.004, name="tower_band")
M.box((0.32, 0.32, 0.20), (0, 0, 0.56), STONE, t1, bevel=0.008, name="clock_chamber")
M.box((0.345, 0.345, 0.02), (0, 0, 0.665), GOLD, t1, bevel=0.004, name="eave_gold")
for sx in (-1, 1):
    for sy in (-1, 1):
        M.cyl(0.02, 0.20, (sx * 0.16, sy * 0.16, 0.56), GOLD, t1, verts=8, bevel=0, name="pillar")
        M.cone(0.026, 0.022, (sx * 0.16, sy * 0.16, 0.67), GOLD, t1, verts=8, name="pillar_cap")
M.cyl(0.25, 0.20, (0, 0, 0.775), STONE_L, t1, verts=4, r2=0.014, rot=(0, 0, PI / 4), bevel=0, name="roof")
M.sphere(0.022, (0, 0, 0.875), GOLD, t1, seg=12, name="finial_ball")
for sx in (-1, 1):
    for sy in (-1, 1):
        c = Vector((sx * 0.178, sy * 0.178, 0.67)); beam(tuple(c), (0, 0, 0.87), 0.007, GOLD, t1, "roof_rib")
        M.gem_mesh(0.016, (sx * 0.15, sy * 0.15, 0.70), GEM, t1, stretch=1.3, name="roof_gem")
M.cone(0.008, 0.06, (0, 0, 0.91), GOLD, t1, verts=8, r2=0.002, name="finial_spike")
# clock faces on +X and -X
HOUR_ANGLES = [i * PI / 6 for i in range(12)]
for side in (1, -1):
    fr = frame(t1, (side * 0.16, 0, 0.56), side)
    M.torus(0.132, 0.014, (0, 0, 0.005), GOLD, fr, seg=40, minor=8, name="bezel")
    M.cyl(0.121, 0.02, (0, 0, 0.002), BRIGHT, fr, verts=40, bevel=0, name="dial")
    for i, a in enumerate(HOUR_ANGLES):
        M.rune(i * 5 + 2, 0.017, (math.sin(a) * 0.092, math.cos(a) * 0.092, 0.013), STONE, fr, name="numeral")
    M.sphere(0.014, (0, 0, 0.03), GOLD, fr, seg=10, name="hub")
for side in (1, -1):
    fr = frame(t1, (side * 0.15, 0, 0.30), side, "plaque")
    M.box((0.12, 0.12, 0.012), (0, 0, 0), GOLD, fr, bevel=0, name="plaque_frame")
    M.box((0.10, 0.10, 0.014), (0, 0, 0.002), STONE, fr, bevel=0, name="plaque")
    M.rune(41, 0.035, (0, 0, 0.012), BRIGHT, fr, name="plaque_rune")
# glowing slits on chamber sides
for sy in (-1, 1):
    M.box((0.07, 0.012, 0.12), (0, sy * 0.162, 0.56), GLOW, t1, bevel=0, name="window")
    M.cone(0.04, 0.05, (0, sy * 0.164, 0.64), GOLD, t1, verts=3, r2=0.0, rot=(sy * PI / 2, 0, 0), name="window_cap")
# two meshing gears on the -Y side
gear(0.14, 16, 0.032, GOLD, t1, (0.0, -0.19, 0.31), (PI / 2, 0, 0), name="gear_big", hole=0.62, spokes=4)
gear(0.075, 9, 0.032, BRONZE, t1, (0.208, -0.19, 0.31), (PI / 2, 0, 0), name="gear_small", hole=0.5, spokes=3, phase=PI / 9)
M.cyl(0.012, 0.09, (0, -0.145, 0.31), GOLD, t1, verts=8, bevel=0, rot=(PI / 2, 0, 0), name="axle")
M.cyl(0.010, 0.07, (0.208, -0.16, 0.31), GOLD, t1, verts=8, bevel=0, rot=(PI / 2, 0, 0), name="axle2")
# corner lamps
for k in range(4):
    a = PI / 4 + k * PI / 2
    x, y = 0.385 * math.cos(a), 0.385 * math.sin(a)
    M.cyl(0.018, 0.12, (x, y, PZ + 0.06), GOLD, t1, verts=8, bevel=0, name="lamp_post")
    M.cyl(0.03, 0.02, (x, y, PZ + 0.125), GOLD, t1, verts=8, bevel=0, name="lamp_cup")
    M.gem_mesh(0.032, (x, y, PZ + 0.19), GEM, t1, stretch=1.5, rot=(0, 0, a), name="lamp_gem")
for a in (0.5, 2.3, 4.1):
    M.sphere(0.035, (0.29 * math.cos(a), 0.29 * math.sin(a), PZ + 0.005), STONE, t1, scale=(1.3, 1, 0.6), seg=10, name="pebble")

# =================== TIER 2 ===================
t2 = T[2]
for side in (1, -1):
    fr = frame(t2, (side * 0.16, 0, 0.56), side, "hands")
    for ang, L, w in ((-PI * 0.33, 0.062, 0.016), (PI * 0.34, 0.098, 0.011)):
        M.box((w, L, 0.008), (math.sin(ang) * L / 2, math.cos(ang) * L / 2, 0.024), GOLD, fr, bevel=0, rot=(0, 0, -ang), name="hand")
        M.cone(0.014, 0.03, (math.sin(ang) * (L + 0.012), math.cos(ang) * (L + 0.012), 0.024), GOLD, fr, verts=3, r2=0.0,
               rot=(-PI / 2 * 0 + (PI / 2), 0, -ang), name="hand_tip") if False else None
    M.sphere(0.02, (0, 0, 0.034), GOLD, fr, seg=10, name="hand_hub")
for sy in (-1, 1):
    y = sy * 0.335
    M.box((0.30, 0.17, 0.22), (0, y, PZ + 0.11), STONE_L, t2, bevel=0.008, name="wing")
    M.box((0.32, 0.19, 0.016), (0, y, PZ + 0.222), GOLD, t2, bevel=0.003, name="wing_band")
    prism(0.21, 0.13, 0.33, STONE, t2, (0, y, PZ + 0.23), name="wing_roof")
    M.sphere(0.018, (0, y, PZ + 0.37), GOLD, t2, seg=10, name="wing_finial")
    for sx in (-1, 1):
        gear(0.088, 12, 0.026, GOLD if sx > 0 else BRONZE, t2, (sx * 0.162, y, PZ + 0.11), (0, PI / 2, 0), hole=0.58, spokes=3,
             name="wing_gear", phase=0.3)
        M.sphere(0.017, (sx * 0.178, y, PZ + 0.11), GLOW, t2, seg=8, name="wing_gem")
# bridge arch of gold pipes between wings and tower
for sy in (-1, 1):
    M.cyl(0.012, 0.1, (0.0, sy * 0.225, PZ + 0.33), GOLD, t2, verts=8, bevel=0, rot=(PI / 2, 0, 0), name="pipe")
# runed ring on plinth
M.torus(0.345, 0.006, (0, 0, PZ + 0.004), GOLD, t2, seg=64, minor=6, name="floor_ring")
M.torus(0.275, 0.004, (0, 0, PZ + 0.004), GOLD, t2, seg=64, minor=6, name="floor_ring2")
for i in range(18):
    a = i * 2 * PI / 18
    x, y = 0.31 * math.cos(a), 0.31 * math.sin(a)
    if abs(y) > 0.2 and abs(x) < 0.17: continue
    M.rune(i * 3 + 1, 0.026, (x, y, PZ + 0.005), GLOW, t2, rot=(0, 0, a + PI / 2), name="floor_rune")
# extra gears on the +Y side of tower
gear(0.11, 14, 0.028, BRONZE, t2, (0.0, 0.17, 0.30), (PI / 2, 0, 0), name="gear_back", hole=0.6, spokes=5)
gear(0.06, 8, 0.028, GOLD, t2, (0.162, 0.17, 0.30), (PI / 2, 0, 0), name="gear_back_s", hole=0.5, spokes=3, phase=0.4)

# =================== TIER 3 ===================
t3 = T[3]
# belfry stage poking out of the roof
M.box((0.17, 0.17, 0.17), (0, 0, 0.82), STONE_L, t3, bevel=0.006, name="belfry")
M.box((0.19, 0.19, 0.016), (0, 0, 0.745), GOLD, t3, bevel=0.003, name="belfry_band")
M.box((0.19, 0.19, 0.016), (0, 0, 0.90), GOLD, t3, bevel=0.003, name="belfry_band2")
for sx in (-1, 1):
    M.box((0.012, 0.06, 0.1), (sx * 0.086, 0, 0.82), BRIGHT, t3, bevel=0, name="belfry_window")
    M.box((0.06, 0.012, 0.1), (0, sx * 0.086, 0.82), BRIGHT, t3, bevel=0, name="belfry_window")
M.cyl(0.15, 0.10, (0, 0, 0.95), STONE, t3, verts=4, r2=0.01, rot=(0, 0, PI / 4), bevel=0, name="belfry_roof")
M.cone(0.008, 0.07, (0, 0, 1.025), GOLD, t3, verts=8, r2=0.002, name="belfry_spike")
for sx in (-1, 1):
    for sy in (-1, 1):
        M.cyl(0.011, 0.17, (sx * 0.085, sy * 0.085, 0.82), GOLD, t3, verts=8, bevel=0, name="belfry_pillar")
# pendulum on +X
piv = Vector((0.20, 0, 0.47))
M.box((0.05, 0.03, 0.025), (0.175, 0, 0.47), GOLD, t3, bevel=0, name="pend_bracket")
M.sphere(0.017, tuple(piv), GOLD, t3, seg=10, name="pend_pivot")
pen = M.group("pendulum", t3); pen.location = tuple(piv); pen.rotation_euler = (0, 0.28, 0)
M.cyl(0.006, 0.25, (0, 0, -0.125), GOLD, pen, verts=8, bevel=0, name="pend_rod")
M.cyl(0.058, 0.022, (0, 0, -0.27), GOLD, pen, verts=32, bevel=0.004, rot=(PI / 2, 0, 0), name="bob_gold")
M.cyl(0.044, 0.03, (0, 0, -0.27), BRIGHT, pen, verts=32, bevel=0, rot=(PI / 2, 0, 0), name="bob_glow")
M.gem_mesh(0.02, (0, 0, -0.34), GEM, pen, stretch=1.6, name="bob_tip")
# floating orbiting gear rings
ORB = [(0.40, 0.25, 0.64, 0.12, 0.5), (3.2, 0.30, 0.82, 0.10, -0.4), (5.0, 0.35, 0.58, 0.09, 0.9)]
for k, (az, rad, z, R, tilt) in enumerate(ORB):
    p = (0.40 * math.cos(az), 0.40 * math.sin(az), z)
    rot = (tilt, 0.35 * (k - 1), az)
    gear(R, 14 - k, 0.022, GOLD if k != 1 else BRONZE, t3, p, rot, hole=0.74, spokes=0, hub=0, name="orbit_gear", phase=k)
    M.torus(R * 0.58, 0.007, p, GLOW, t3, rot=rot, seg=32, minor=6, name="orbit_core")
    M.gem_mesh(0.02, p, GEM, t3, stretch=1.4, name="orbit_gem")
M.torus(0.40, 0.004, (0, 0, 0.69), GLOW, t3, rot=(0.22, 0.1, 0), seg=96, minor=6, name="orbit_path")
# banners
for k, a in enumerate((1.13, 2.0, 4.28, 5.15)):
    x, y = 0.40 * math.cos(a), 0.40 * math.sin(a)
    M.cyl(0.011, 0.50, (x, y, PZ + 0.25), GOLD, t3, verts=8, bevel=0, name="pole")
    M.sphere(0.02, (x, y, PZ + 0.51), GOLD, t3, seg=10, name="pole_ball")
    bg = M.group("banner", t3); bg.location = (x, y, PZ + 0.44); bg.rotation_euler = (0, 0, a + PI / 2 + 0.2 * (-1) ** k)
    M.box((0.11, 0.008, 0.012), (0, 0, 0.0), GOLD, bg, bevel=0, name="cross")
    M.box((0.095, 0.006, 0.19), (0, 0, -0.10), BANNER, bg, bevel=0, name="cloth")
    M.box((0.095, 0.008, 0.01), (0, 0, -0.195), GOLD, bg, bevel=0, name="hem")
    M.box((0.062, 0.006, 0.062), (0, 0, -0.215), BANNER, bg, bevel=0, rot=(0, PI / 4, 0), name="tail")
    M.rune(k * 11 + 4, 0.03, (0, -0.006, -0.10), GLOW, bg, rot=(PI / 2, 0, 0), name="banner_rune")
# gold wire stays
for a in (0.35, 3.55):
    pass

# =================== TIER 4 ===================
t4 = T[4]
CZ = 1.04
M.cyl(0.03, 0.04, (0, 0, 1.0), GOLD, t4, verts=10, bevel=0.003, r2=0.02, name="spire_neck")
# armillary
ARM = [(0.185, (0, 0, 0)), (0.17, (PI / 2, 0, 0)), (0.17, (0, PI / 2, 0.0)), (0.155, (PI / 3, PI / 5, 0.0))]
for k, (R, rot) in enumerate(ARM):
    M.torus(R, 0.0075 if k else 0.009, (0, 0, CZ), GOLD if k % 2 == 0 else BRONZE, t4, rot=rot, seg=48, minor=8, name="arm_ring")
M.torus(0.185, 0.0035, (0, 0, CZ), GLOW, t4, rot=(0, 0, 0), seg=48, minor=6, name="arm_inner")
M.sphere(0.045, (0, 0, CZ), BRIGHT, t4, seg=16, name="arm_orb")
for k in range(4):
    a = k * PI / 2 + 0.3
    M.gem_mesh(0.017, (0.185 * math.cos(a), 0.185 * math.sin(a), CZ), GEM, t4, stretch=1.4, rot=(0, 0, a), name="arm_gem")
# floating stone clock fragments
for k in range(7):
    a = k * 2 * PI / 7 + 0.5; r = 0.43 + 0.05 * (k % 2); z = 0.50 + 0.085 * k
    a0 = rnd.uniform(0, PI * 2); span = rnd.uniform(0.6, 1.0)
    rot = (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), a + PI / 2)
    p = (r * math.cos(a), r * math.sin(a), z)
    fg = fragment(0.035, 0.10, a0, a0 + span, 0.03, STONE_L, t4, p, rot, k)
    fg2 = fragment(0.098, 0.106, a0, a0 + span, 0.036, GOLD, t4, p, rot, k)
    gh = M.group("frag_marks", t4); gh.location = p; gh.rotation_euler = rot
    for j in range(2):
        aa = a0 + span * (0.3 + 0.4 * j)
        M.rune(k * 3 + j, 0.014, (math.cos(aa) * 0.07, math.sin(aa) * 0.07, 0.017), GLOW, gh, rot=(0, 0, aa), name="frag_rune")
# spire gold detailing
for a in (0, PI / 2, PI, 3 * PI / 2):
    pass

# =================== TIER 5 ===================
t5 = T[5]
# pocket watch crown at the centre of the armillary
wg = M.group("pocket_watch", t5); wg.location = (0, 0, CZ); wg.rotation_euler = (0, 0, 0.0)
M.cyl(0.098, 0.045, (0, 0, 0), GOLD, wg, verts=40, bevel=0.006, rot=(0, PI / 2, 0), name="watch_case")
for sx in (-1, 1):
    fr = frame(wg, (sx * 0.0225, 0, 0), sx, "watch_face")
    M.torus(0.09, 0.008, (0, 0, 0.0), GOLD, fr, seg=40, minor=8, name="watch_bezel")
    M.cyl(0.082, 0.012, (0, 0, 0.002), BRIGHT, fr, verts=40, bevel=0, name="watch_dial")
    for i, a in enumerate(HOUR_ANGLES):
        M.rune(i * 5 + 9, 0.011, (math.sin(a) * 0.062, math.cos(a) * 0.062, 0.01), STONE, fr, name="watch_numeral")
    for ang, L, w in ((-PI * 0.7, 0.04, 0.011), (PI * 0.1, 0.06, 0.008)):
        M.box((w, L, 0.006), (math.sin(ang) * L / 2, math.cos(ang) * L / 2, 0.016), GOLD, fr, bevel=0, rot=(0, 0, -ang), name="watch_hand")
    M.sphere(0.011, (0, 0, 0.022), GOLD, fr, seg=8, name="watch_hub")
M.cyl(0.02, 0.03, (0, 0, 0.108), GOLD, wg, verts=12, bevel=0.003, name="watch_crown_stem")
M.cyl(0.026, 0.02, (0, 0, 0.13), GOLD, wg, verts=12, bevel=0.003, name="watch_crown_knob")
M.torus(0.034, 0.007, (0, 0, 0.165), GOLD, wg, rot=(0, PI / 2, 0), seg=24, minor=8, name="watch_bow")
# crown prongs around the armillary base
for k in range(8):
    a = k * PI / 4
    M.cone(0.011, 0.075, (0.085 * math.cos(a), 0.085 * math.sin(a), 0.99), GOLD, t5, verts=6, r2=0.003,
           rot=(0.5 * math.sin(a), -0.5 * math.cos(a), 0), name="prong")
    M.gem_mesh(0.014, (0.11 * math.cos(a), 0.11 * math.sin(a), 1.03), GEM, t5, stretch=1.4, name="prong_gem")
# double halos of rune-numerals
def halo(R, z, tilt, count, size, name, spin=0.0):
    g = M.group(name, t5); g.location = (0, 0, z); g.rotation_euler = (tilt[0], tilt[1], spin)
    M.torus(R, 0.007, (0, 0, 0), GOLD, g, seg=96, minor=8, name="halo_gold")
    M.torus(R + 0.03, 0.003, (0, 0, 0), GLOW, g, seg=96, minor=6, name="halo_glow_out")
    M.torus(R - 0.03, 0.003, (0, 0, 0), GLOW, g, seg=96, minor=6, name="halo_glow_in")
    for i in range(count):
        a = 2 * PI * i / count
        M.rune(i * 7 + 3, size, (math.cos(a) * R, math.sin(a) * R, 0), BRIGHT, g, rot=(PI / 2, 0, a + PI / 2), name="halo_rune")
    return g
halo(0.46, 0.80, (0.20, -0.12), 12, 0.034, "halo_outer")
halo(0.34, 1.05, (-0.25, 0.18), 12, 0.030, "halo_inner", spin=0.3)
# beams of blue light
for k in range(4):
    a = PI / 4 + k * PI / 2
    x, y = 0.385 * math.cos(a), 0.385 * math.sin(a)
    beam((x, y, PZ + 0.2), (x * 0.6, y * 0.6, 1.24), 0.013, BEAM, t5, "beam_lamp")
for k in range(8):
    a = k * PI / 4 + 0.2
    beam((0, 0, CZ + 0.02), (0.42 * math.cos(a), 0.42 * math.sin(a), CZ + 0.14), 0.009, BEAM, t5, "beam_ray")
beam((0, 0, CZ + 0.1), (0, 0, 1.3), 0.02, BEAM, t5, "beam_up")
# drifting sparks
for i in range(48):
    a = rnd.uniform(0, 2 * PI); r = rnd.uniform(0.12, 0.50); z = rnd.uniform(0.25, 1.28)
    m = BRIGHT if i % 3 else GOLD
    M.gem_mesh(rnd.uniform(0.006, 0.013), (r * math.cos(a), r * math.sin(a), z), m, t5, stretch=1.5,
               rot=(rnd.random(), rnd.random(), rnd.random()), name="spark")
# glowing gold rune bands on tower
for side in (1, -1):
    for z in (0.22, 0.35):
        pass
for k in range(12):
    a = k * PI / 6 + 0.26
    M.rune(k * 13 + 5, 0.022, (0.215 * math.cos(a), 0.215 * math.sin(a), PZ + 0.005), BRIGHT, t5, rot=(0, 0, a + PI / 2), name="floor_rune2")
M.torus(0.215, 0.005, (0, 0, PZ + 0.004), GOLD, t5, seg=48, minor=6, name="floor_ring3")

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
    M.render_preview("dbg_work_%d" % mx, views=((35, 14), (215, 14)), dist=2.75, target_z=0.64, res=700)
    print("DBG tris", M.tri_count())
else:
    M.finish(NAME, dist=2.75, target_z=0.64)
