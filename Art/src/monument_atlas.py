import sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import bpy
import mystic as M
from math import pi, sin, cos
from mathutils import Euler, Vector

TIER_MAX = int(os.environ.get("TIER_MAX", "5"))
M.reset()
rnd = random.Random(7)
S, SL = M.stone(), M.stone_light()
GOLD = M.mat("GoldBright", (1.0, 0.80, 0.30), 1.0, 0.2)
GLV = M.mat("GlowViolet", (0.62, 0.30, 1.0), 0, 0.5, (0.62, 0.30, 1.0), 2.2)
GLP = M.mat("GlowPink", (1.0, 0.25, 0.75), 0, 0.5, (1.0, 0.25, 0.75), 2.2)
GEMV = M.gem("atlas", 1.4)
GEMP = M.mat("GemPink", (1.0, 0.3, 0.8), 0, 0.08, (1.0, 0.3, 0.8), 1.4, 0.92)
WING = [M.mat("WingV", (0.50, 0.25, 1.0), 0, 0.4, (0.5, 0.25, 1.0), 1.1, 0.5),
        M.mat("WingM", (0.75, 0.28, 0.95), 0, 0.4, (0.75, 0.28, 0.95), 0.9, 0.42),
        M.mat("WingP", (1.0, 0.35, 0.8), 0, 0.4, (1.0, 0.35, 0.8), 0.9, 0.4)]
BANNER = M.cloth((0.50, 0.08, 0.62))

root = M.group("monument_atlas")
t = [None] + [M.group("tier%d" % i, root) for i in range(1, 6)]
GC = (0, 0, 0.47)  # gate centre


def sprite(T, loc, yaw, s=1.0, mat_body=None):
    g = M.group("messenger", T); g.location = loc; g.rotation_euler = (0, 0, yaw); g.scale = (s, s, s)
    M.box((0.05, 0.035, 0.012), (0, 0, 0), GOLD, g, 0.002, "env")
    M.box((0.052, 0.005, 0.004), (0, 0, 0.007), GLP, g, 0.0, "flap", rot=(0, 0, 0))
    M.sphere(0.009, (0.0, 0, 0.012), GLP, g, seg=8, name="seal")
    for sd in (-1, 1):
        M.sphere(1, (0, sd * 0.045, 0.02), WING[2], g, (0.018, 0.045, 0.004), 8, "wing", ) .rotation_euler = (sd * 0.5, 0, 0)
    for k in range(4):
        M.sphere(0.012 - k * 0.0025, (-0.045 - k * 0.04, 0, 0), GLP if k % 2 else GLV, g, seg=8, name="trail")
    return g


def orbit_pos(a, k=0.0):
    return (0.68 * cos(a), 0.6 * sin(a), 0.5 + 0.22 * sin(1.5 * a + 1 + k))


def orbit_sprite(T, a, s=1.0, k=0.0):
    return sprite(T, orbit_pos(a, k), a + pi / 2, s * 1.5)


def island(T, x, y, z, s=1.0, crystal=True):
    M.cyl(0.09 * s, 0.035 * s, (x, y, z), SL, T, 8, 0.006, "isle_top")
    M.cyl(0.02 * s, 0.1 * s, (x, y, z - 0.065 * s), S, T, 7, 0.0, "isle_root", r2=0.088 * s)
    M.box((0.05 * s, 0.01 * s, 0.01 * s), (x, y - 0.088 * s, z), GLV, T, 0, "isle_glow")
    if crystal:
        M.gem_mesh(0.025 * s, (x, y, z + 0.06 * s), GEMP, T, 2.0, "isle_gem")


def slab(T, y, z):
    M.box((0.28, 0.17, 0.045), (0, y, z), SL, T, 0.008, "step_slab")
    M.box((0.2, 0.01, 0.012), (0, y - 0.088, z + 0.012), GLV, T, 0, "slab_glow")


def banner(T, x):
    for i in range(3):
        M.box((0.085, 0.008, 0.05), (x, -0.083, 0.725 - i * 0.045), BANNER, T, 0.002, "banner",
              rot=(0, 0, 0.05 * (-1) ** i))
    M.box((0.06, 0.008, 0.06), (x, -0.083, 0.60), BANNER, T, 0.002, "tail", rot=(0, pi / 4, 0))
    M.box((0.11, 0.014, 0.014), (x, -0.083, 0.755), GOLD, T, 0.003, "rod")
    M.rune(int(x * 100) + 5, 0.022, (x, -0.092, 0.68), GLP, T, rot=(pi / 2, 0, 0))


def obelisk(T, x, y, h, rot=0):
    M.box((0.09, 0.09, 0.04), (x, y, 0.065), SL, T, 0.008, "ob_base")
    M.box((0.06, 0.06, h), (x, y, 0.085 + h / 2), S, T, 0.008, "obelisk")
    M.cone(0.052, 0.05, (x, y, 0.085 + h + 0.02), GOLD, T, 4, "ob_cap", r2=0.0, rot=(0, 0, pi / 4))
    for k in range(int(h / 0.09)):
        M.rune(k + int(x * 50), 0.02, (x, y - 0.032, 0.14 + k * 0.08), GLP, T, rot=(pi / 2, 0, 0))
    M.gem_mesh(0.022, (x, y, 0.085 + h + 0.09), GEMP, T, 1.7, "ob_gem")


def orbit_ring(T, R, r, rot, mat, gmat, n, phase=0.0, gs=0.035):
    M.torus(R, r, GC, mat, T, rot=rot, seg=64, minor=10, name="orbit_ring")
    m = Euler(rot, 'XYZ').to_matrix()
    for i in range(n):
        a = 2 * pi * i / n + phase
        p = m @ Vector((R * cos(a), R * sin(a), 0)) + Vector(GC)
        M.gem_mesh(gs, tuple(p), gmat, T, 1.5, "orbit_gem")


def spiral(T, n, turns, r0, r1, phase, mats, y0=-0.012, gs=0.013):
    for i in range(n):
        u = i / (n - 1)
        a = phase + turns * 2 * pi * u
        r = r0 + (r1 - r0) * u
        M.gem_mesh(gs * (1.3 - 0.5 * u), (r * cos(a), y0 + 0.02 * u, GC[2] + r * sin(a)), mats[i % len(mats)], T, 1.4, "vortex_gem")


# ================= tier 1: charming shrine with vortex =================
T = t[1]
M.cyl(0.46, 0.08, (0, 0, 0.04), S, T, 8, 0.012, "plinth", rot=(0, 0, pi / 8))
M.cyl(0.38, 0.06, (0, 0, 0.11), SL, T, 8, 0.01, "step", rot=(0, 0, pi / 8))
for sx in (-1, 1):
    x = sx * 0.2
    M.box((0.17, 0.15, 0.06), (x, 0, 0.17), SL, T, 0.01, "pbase")
    M.box((0.12, 0.11, 0.54), (x, 0, 0.47), S, T, 0.012, "pillar")
    for i, y in enumerate((-1, 1)):
        for k in range(3):
            M.rune(sx * 5 + k * 3 + i, 0.032, (x, y * 0.058, 0.32 + k * 0.14), GLP if k % 2 else GLV, T,
                   rot=(pi / 2 * (1 if y < 0 else -1), 0, 0))
M.box((0.58, 0.15, 0.12), (0, 0, 0.80), S, T, 0.015, "lintel")
M.box((0.2, 0.16, 0.06), (0, 0, 0.88), SL, T, 0.012, "keystone")
M.gem_mesh(0.035, (0, -0.082, 0.80), GEMP, T, 1.3, "lintel_gem")
for r, m in ((0.055, GLP), (0.095, GLV), (0.135, GLP)):
    M.torus(r, 0.008, GC, m, T, rot=(pi / 2, 0, 0), seg=40, minor=8, name="vortex_ring")
M.gem_mesh(0.05, GC, GEMV, T, 1.6, "gate_gem")
M.cyl(0.14, 0.01, (0, 0.012, GC[2]), M.mat("VortexDisc", (0.45, 0.15, 0.9), 0, 0.3, (0.6, 0.2, 1.0), 1.0, 0.6), T, 40, 0, "vortex_disc", rot=(pi / 2, 0, 0))
spiral(T, 14, 1.6, 0.07, 0.125, 0.0, [GEMV, GEMP])
slab(T, -0.60, 0.09)
slab(T, -0.80, 0.045)
orbit_sprite(T, -0.9)
orbit_sprite(T, 2.2, 0.9, 1.5)

# ================= tier 2: banners, rune obelisks, gold, more vortex =================
T = t[2]
M.cyl(0.60, 0.045, (0, 0, 0.0225), S, T, 8, 0.01, "step_low", rot=(0, 0, pi / 8))
for i in range(8):
    a = 2 * pi * i / 8 + pi / 8
    M.box((0.04, 0.04, 0.014), (cos(a) * 0.55, sin(a) * 0.55, 0.052), GOLD, T, 0.004, "stud")
M.rune_ring(0.43, 8, 0.03, 0.1, GLP, T, tilt=-pi / 2).name = "plinth_runes"
for sx in (-1, 1):
    for z in (0.26, 0.46, 0.64):
        M.box((0.138, 0.128, 0.032), (sx * 0.2, 0, z), GOLD, T, 0.005, "band")
    banner(T, sx * 0.2)
M.box((0.6, 0.16, 0.028), (0, 0, 0.74), GOLD, T, 0.005, "lintel_band")
obelisk(T, -0.33, -0.30, 0.26)
obelisk(T, 0.33, -0.30, 0.26)
for r, m in ((0.035, GLP), (0.155, GLV)):
    M.torus(r, 0.009, GC, m, T, rot=(pi / 2, 0, 0), seg=40, minor=8, name="vortex_ring")
spiral(T, 14, 1.6, 0.07, 0.125, pi, [GEMP, GEMV])
slab(T, -1.0, 0.02)
island(T, -0.72, -0.35, 0.32, 1.0)
orbit_sprite(T, 0.4, 1.0, 0.5)
orbit_sprite(T, 3.6, 1.0, 1.0)

# ================= tier 3: grander =================
T = t[3]
for sx in (-1, 1):
    x = sx * 0.26
    M.box((0.1, 0.12, 0.05), (x, 0, 0.885), SL, T, 0.01, "cap")
    M.box((0.11, 0.13, 0.02), (x, 0, 0.92), GOLD, T, 0.004, "capband")
    M.cone(0.04, 0.12, (x, 0, 1.0), GOLD, T, 4, "spire", r2=0.0, rot=(0, 0, pi / 4))
    M.gem_mesh(0.03, (x, 0, 1.1), GEMP, T, 1.6, "fin_gem")
    for sd in (-1, 1):
        for k in range(4):
            M.cone(0.012, 0.15 - k * 0.025, (x + sd * (0.07 + 0.02 * k), 0, 0.97 + k * 0.026), GOLD, T, 8, "fw",
                   rot=(0, sd * (1.15 - k * 0.2), 0), r2=0.002)
orbit_ring(T, 0.33, 0.014, (0.3, 0, 0), GLV, GEMP, 7, 0.4)
orbit_ring(T, 0.42, 0.012, (-0.4, 0.3, 0), GLP, GEMV, 9, 0.0, 0.03)
obelisk(T, -0.33, 0.30, 0.38)
obelisk(T, 0.33, 0.30, 0.38)
island(T, 0.78, -0.25, 0.55, 1.1)
island(T, -0.80, 0.0, 0.62, 0.8)
island(T, 0.75, 0.3, 0.2, 0.7, False)
for a, k in ((1.3, 0.2), (2.9, 1.7), (4.6, 2.4)):
    orbit_sprite(T, a, 1.15, k)

# ================= tier 4: open outer arch of floating blocks =================
T = t[4]
AC = (0, 0.14, 0.55); AR = 0.5
for sx in (-1, 1):
    x = sx * 0.5
    M.box((0.15, 0.17, 0.06), (x, 0.14, 0.17), SL, T, 0.01, "opbase")
    M.box((0.11, 0.13, 0.4), (x, 0.14, 0.37), S, T, 0.012, "outer_pillar")
    M.box((0.02, 0.135, 0.3), (x, 0.14, 0.37), GLP, T, 0.003, "strip")
    M.box((0.13, 0.15, 0.035), (x, 0.14, 0.59), GOLD, T, 0.005, "oband")
    M.gem_mesh(0.03, (x, 0.14, 0.65), GEMV, T, 1.6, "opgem")
for i in range(9):
    ph = math.radians(12 + i * 19.5)
    if i == 4: continue
    p = (AR * cos(ph), AC[1], AC[2] + AR * sin(ph))
    rot = (0, -(ph + pi / 2), 0)
    M.box((0.11, 0.11, 0.07), p, S, T, 0.01, "arc_block", rot=rot)
    q = (AR * cos(ph) * 0.97, AC[1] - 0.057, AC[2] + AR * sin(ph) * 0.97)
    M.box((0.07, 0.008, 0.012), q, GLP if i % 2 else GLV, T, 0, "arc_glow", rot=rot)
M.box((0.16, 0.13, 0.12), (0, 0.14, 1.05), GOLD, T, 0.012, "arc_key")
M.gem_mesh(0.03, (0, 0.07, 1.05), GEMP, T, 1.3, "key_gem")
M.torus(0.165, 0.011, GC, GLV, T, rot=(pi / 2, 0, 0), seg=48, minor=8, name="vortex_rim")
M.gem_mesh(0.12, GC, M.mat("GemShell", (0.8, 0.3, 1.0), 0, 0.05, (0.8, 0.3, 1.0), 0.6, 0.28), T, 1.5, "big_gem")
spiral(T, 18, 2.2, 0.03, 0.15, pi / 2, [GEMP, GEMV, GEMP])
fr = [(-0.62, -0.1, 0.78, .05), (0.64, 0.05, 0.9, .045), (-0.6, 0.15, 0.3, .04), (0.62, -0.12, 0.4, .04),
      (-0.3, -0.38, 0.95, .035), (0.3, 0.4, 0.95, .04), (0.0, -0.5, 0.75, .035), (-0.35, 0.45, 0.55, .04)]
for i, (x, y, z, s) in enumerate(fr):
    M.box((s * 1.6, s, s * 1.2), (x, y, z), S, T, 0.008, "fragment", rot=(rnd.random(), rnd.random(), rnd.random()))
    M.gem_mesh(s * 0.35, (x, y, z + s * 1.0), GEMP if i % 2 else GEMV, T, 1.4, "frag_gem")
island(T, -0.9, -0.5, 0.42, 1.0)
island(T, 0.0, -0.95, 0.12, 0.9)
for a, k in ((0.0, 0.4), (1.9, 2.0), (3.2, 0.8), (5.4, 1.2)):
    orbit_sprite(T, a, 1.3, k)

# ================= tier 5: legendary =================
T = t[5]
rows = [(0.66, 7, 0.78, -20, 62, 0.0), (0.60, 6, 0.62, -30, 48, -0.07), (0.54, 5, 0.46, -42, 28, -0.14)]
for side in (1, -1):
    for ri, (pz, n, L0, a0, a1, py) in enumerate(rows):
        for k in range(n):
            th = math.radians(a0 + (a1 - a0) * k / (n - 1))
            L = min(L0 * (0.85 + 0.15 * (1 - k / n)), 0.55 / max(sin(th), 0.3)) if th > 0 else L0
            piv = M.group("wingpiv", T)
            piv.location = (side * 0.5, py, pz)
            piv.rotation_euler = (0, -th, pi if side < 0 else 0)
            M.sphere(1, (L / 2 + 0.03, 0, 0), WING[ri], piv, (L / 2, 0.006, 0.055 + 0.01 * ri), 12, "feather")
    for k in range(5):   # bright quills
        th = math.radians(-10 + k * 16)
        piv = M.group("quillpiv", T)
        piv.location = (side * 0.5, -0.03, 0.62); piv.rotation_euler = (0, -th, pi if side < 0 else 0)
        M.cyl(0.008, 0.5, (0.3, 0, 0), GOLD, piv, 6, 0, "quill", rot=(0, pi / 2, 0))
M.torus(0.56, 0.01, (0, 0.2, 0.6), GLP, T, rot=(pi / 2, 0, 0), seg=72, minor=10, name="halo_outer")
M.torus(0.47, 0.008, (0, 0.14, 0.6), GLV, T, rot=(pi / 2, 0, 0), seg=72, minor=10, name="halo_inner")
M.torus(0.36, 0.008, (0, 0.1, 0.6), GOLD, T, rot=(pi / 2, 0, 0), seg=64, minor=8, name="halo_gold")
M.box((0.5, 0.12, 0.03), (0, 0.14, 1.12), GOLD, T, 0.005, "crown_band")
for i, (x, s) in enumerate(zip((-0.2, -0.1, 0, 0.1, 0.2), (0.025, 0.033, 0.045, 0.033, 0.025))):
    M.gem_mesh(s, (x, 0.14, 1.135 + s * 1.5), GEMP if i % 2 == 0 else GEMV, T, 1.9, "crown_gem")
for a, k in ((0.7, 0.0), (2.4, 1.0), (4.0, 2.0), (5.0, 0.6)):
    orbit_sprite(T, a, 1.5, k)
for i in range(45):
    a = rnd.uniform(0, 2 * pi); r = rnd.uniform(0.55, 1.0)
    p = (r * cos(a), 0.9 * r * sin(a), rnd.uniform(0.15, 1.2))
    M.gem_mesh(rnd.uniform(0.007, 0.016), p, [GLP, GLV, GOLD][i % 3], T, 1.0, "spark", rot=(rnd.random(), rnd.random(), 0))

# ---- debug: strip higher tiers ----
def desc(o, r):
    while o:
        if o == r: return True
        o = o.parent
    return False
for i in range(TIER_MAX + 1, 6):
    for o in list(bpy.data.objects):
        if desc(o, t[i]): bpy.data.objects.remove(o)
name = "monument_atlas" if TIER_MAX == 5 else "dbg_atlas_t%d" % TIER_MAX
M.finish(name, target_z=0.6, dist={1: 2.0, 2: 2.2, 3: 2.6}.get(TIER_MAX, 3.0))
