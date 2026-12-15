"""machines family: fantastical machines and workshops (11 sub-types by seed % 11). Original, generated, CC0."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from looks import *
import looks
from mathutils import Vector

KINDS = ["forge", "observatory", "airship", "windmill", "engine", "orrery", "foundry", "loom", "lab", "rocket", "musicbox"]
NOUNS = ["Forge", "Observatory", "Airship", "Windmill", "Engine", "Orrery", "Foundry", "Loom"]
Z0 = 0.08

def B(size, loc, m, p, rot=(0, 0, 0)): return box(size, loc, m, p, bevel=0, rot=rot)
def C(r, h, loc, m, p, verts=16, rot=(0, 0, 0), r2=None): return cyl(r, h, loc, m, p, verts=verts, bevel=0, rot=rot, r2=r2)

def gear(r, teeth, th, loc, m, p, rot=(0, 0, 0), hubm=None):
    """Real toothed gear, axis along local Z."""
    bm = bmesh.new()
    n = teeth * 4
    ri = r * 0.8
    prof = []
    for i in range(teeth):
        a0 = 2 * math.pi * i / teeth; s = 2 * math.pi / teeth
        for k, (f, rad) in enumerate(((0.0, ri), (0.2, r), (0.5, r), (0.7, ri))):
            a = a0 + f * s; prof.append((math.cos(a) * rad, math.sin(a) * rad))
    top = [bm.verts.new((x, y, th / 2)) for x, y in prof]
    bot = [bm.verts.new((x, y, -th / 2)) for x, y in prof]
    bm.faces.new(top); bm.faces.new(bot[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((top[i], bot[i], bot[j], top[j]))
    me = bpy.data.meshes.new("gear"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("gear", me); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; me.materials.append(m); o.parent = p
    for pl in me.polygons: pl.use_smooth = False
    if hubm:
        h = C(r * 0.3, th * 1.5, (0, 0, 0), hubm, o, verts=10)
    return o

def pipe(p0, p1, r, m, p):
    a, b = Vector(p0), Vector(p1); d = b - a
    e = d.to_track_quat('Z', 'Y').to_euler()
    return C(r, d.length, (a + b) / 2, m, p, verts=10, rot=e)

def flag(x, y, z0, h, m, mc, p, c):
    C(0.008, h, (x, y, z0 + h / 2), m, p, verts=6)
    B((0.012, 0.15, 0.1), (x, y + 0.08, z0 + h - 0.06), mc, p)
    sphere(0.02, (x, y, z0 + h), m, p, seg=8)

def puffs(x, y, z, n, m, p, c):
    for i in range(n):
        sphere(0.05 + 0.012 * i, (x + 0.03 * i * c.uni(-1, 1), y + 0.03 * i, z + 0.07 * i), m, p, seg=10)

# ------------------------------------------------------------------ tier 1 bodies
def base(c, t, kind):
    sh = c.pick([6, 8, 12, 16])
    wide = kind in ("loom", "foundry", "musicbox")
    if wide: B((1.0, 0.8, 0.08), (0, 0, 0.04), c.m.stone(), t); B((1.04, 0.84, 0.02), (0, 0, 0.07), c.m.metal(), t)
    else:
        C(0.52, 0.08, (0, 0, 0.04), c.m.stone(), t, verts=sh)
        torus(0.5, 0.012, (0, 0, 0.08), c.m.metal(), t, seg=32, minor=6)

def t1_forge(c, t):
    s, p, m = c.m.stone2(), c.m.primary(), c.m.metal()
    B((0.6, 0.46, 0.38), (0, 0, Z0 + 0.19), s, t)
    B((0.66, 0.5, 0.05), (0, 0, Z0 + 0.4), c.m.stone(), t)
    cone(0.44, 0.22, (0, 0, Z0 + 0.52), p, t, verts=4, r2=0.0, rot=(0, 0, math.pi / 4)).scale = (0.8, 0.6, 1)
    B((0.02, 0.26, 0.2), (0.3, 0, Z0 + 0.16), c.m.glow(2.5), t)
    B((0.05, 0.32, 0.26), (0.31, 0, Z0 + 0.17), c.m.stone(), t).scale = (1, 1, 1)
    B((0.02, 0.22, 0.16), (0.335, 0, Z0 + 0.15), c.m.glow(3), t)
    ch = c.uni(0.5, 0.75)
    C(0.075, ch, (-0.15, -0.1, Z0 + 0.4 + ch / 2), s, t, verts=12, r2=0.06)
    torus(0.07, 0.015, (-0.15, -0.1, Z0 + 0.4 + ch), m, t, seg=16, minor=6)
    puffs(-0.15, -0.1, Z0 + 0.45 + ch, 3, c.m.stone2(), t, c)
    B((0.14, 0.1, 0.06), (0.5, 0.2, Z0 + 0.14), m, t); B((0.07, 0.07, 0.08), (0.5, 0.2, Z0 + 0.04), c.m.stone(), t)
    return Z0 + 0.4 + ch, 0.45

def t1_observatory(c, t):
    s, p, m = c.m.stone2(), c.m.primary(), c.m.metal()
    h = c.uni(0.4, 0.55)
    C(0.3, h, (0, 0, Z0 + h / 2), s, t, verts=c.pick([8, 12, 16]), r2=0.26)
    torus(0.27, 0.02, (0, 0, Z0 + h), m, t, seg=24, minor=6)
    sphere(0.27, (0, 0, Z0 + h), p, t, scale=(1, 1, 0.85), seg=20)
    B((0.1, 0.07, 0.3), (0.2, 0, Z0 + h + 0.12), c.m.glow(1.5), t, rot=(0, 0.9, 0))
    L = c.uni(0.35, 0.5)
    C(0.045, L, (0.34, 0, Z0 + h + 0.22), m, t, verts=12, rot=(0, -1.0, 0), r2=0.06)
    B((0.02, 0.02, 0.01), (0, 0, 0), m, t)
    B((0.14, 0.08, 0.2), (0.5, 0.2, Z0 + 0.1), c.m.stone(), t)
    gem_mesh(0.05, (0.5, 0.2, Z0 + 0.3), c.m.gem(), t)
    for i in range(3):
        a = i * 2.1 + 0.5; C(0.012, 0.18, (0.38 * math.cos(a), 0.38 * math.sin(a), Z0 + 0.09), m, t, verts=6)
    return Z0 + h + 0.3, 0.45

def t1_airship(c, t):
    p, m, cl = c.m.primary(), c.m.metal(), c.m.cloth()
    C(0.04, 0.35, (-0.3, 0.2, Z0 + 0.17), c.m.stone2(), t, verts=8)
    sx, sy = c.uni(1.2, 1.8), c.uni(0.65, 0.95)
    sphere(0.3, (0, 0, 0.8), p, t, scale=(sx, sy, sy), seg=24)
    for i in range(3): torus(0.3 * sy * (1 - 0.0), 0.012, (0.3 * sx * (i - 1) * 0.55, 0, 0.8), m, t, rot=(0, math.pi / 2, 0), seg=20, minor=5).scale = (1, 1, 1)
    B((0.34, 0.2, 0.12), (0, 0, 0.45), c.m.stone2(), t); B((0.36, 0.22, 0.03), (0, 0, 0.52), m, t)
    for sx_ in (-0.14, 0.14):
        for sy_ in (-0.08, 0.08): pipe((sx_, sy_, 0.52), (sx_ * 1.8, sy_ * 1.2, 0.8 - 0.2 * sy), 0.006, m, t)
    pipe((-0.3, 0.2, Z0 + 0.35), (-0.15, 0.1, 0.48), 0.006, m, t)
    B((0.02, 0.02, 0.01), (0, 0, 0), m, t)
    ex = 0.3 * sx
    B((0.18, 0.015, 0.3 * sy + 0.1), (-ex + 0.03, 0, 0.8), cl, t); B((0.18, 0.3 * sy + 0.1, 0.015), (-ex + 0.03, 0, 0.8), cl, t)
    C(0.05, 0.015, (-0.22, 0, 0.45), m, t, verts=12, rot=(0, math.pi / 2, 0))
    for k in range(c.pick([2, 3, 4])): B((0.01, 0.12, 0.03), (-0.235, 0, 0.45), c.m.glow(), t, rot=(k * 1.2, 0, 0))
    return 0.8 + 0.3 * sy, 0.5

def t1_windmill(c, t):
    s, p, m = c.m.stone2(), c.m.primary(), c.m.metal()
    h = c.uni(0.55, 0.7)
    C(0.27, h, (0, 0, Z0 + h / 2), s, t, verts=c.pick([6, 8, 12]), r2=0.17)
    cone(0.22, 0.25, (0, 0, Z0 + h + 0.1), p, t, verts=c.pick([6, 8, 12]), r2=0.0)
    B((0.1, 0.16, 0.2), (0.24, 0, Z0 + 0.1), c.m.stone(), t)
    B((0.1, 0.06, 0.08), (0.18, 0, Z0 + h * 0.5), c.m.glow(), t)
    z = Z0 + h
    C(0.04, 0.2, (0.2, 0, z), m, t, verts=10, rot=(0, math.pi / 2, 0))
    sphere(0.06, (0.31, 0, z), m, t, seg=10)
    nb = c.pick([4, 4, 6, 8])
    for i in range(nb):
        a = 2 * math.pi * i / nb + 0.3
        o = B((0.015, 0.1, 0.4), (0.3, 0, z), c.m.cloth(), t)
        o.location = (0.3, -math.sin(a) * 0.25, z + math.cos(a) * 0.25); o.rotation_euler = (a, 0, 0)
        o = B((0.02, 0.03, 0.44), (0.3, 0, z), m, t)
        o.location = (0.3, -math.sin(a) * 0.25 + 0.05 * math.cos(a), z + math.cos(a) * 0.25 + 0.05 * math.sin(a)); o.rotation_euler = (a, 0, 0)
    return z + 0.35, 0.5

def t1_engine(c, t):
    s, p, m = c.m.stone2(), c.m.primary(), c.m.metal()
    B((0.7, 0.4, 0.22), (0, 0, Z0 + 0.11), p, t)
    B((0.5, 0.3, 0.2), (-0.05, 0, Z0 + 0.32), s, t)
    C(0.1, 0.35, (-0.2, 0, Z0 + 0.6), m, t, verts=14)
    torus(0.1, 0.015, (-0.2, 0, Z0 + 0.78), p, t, seg=16, minor=6)
    g1 = c.randint(10, 16) if hasattr(c, 'randint') else c.rng.randint(10, 16)
    gear(0.28, g1, 0.06, (0.2, -0.22, Z0 + 0.4), m, t, rot=(math.pi / 2, 0, 0), hubm=c.m.primary())
    gear(0.15, c.rng.randint(6, 10), 0.06, (0.43, -0.22, Z0 + 0.2), c.m.secondary(), t, rot=(math.pi / 2, 0, 0.2), hubm=m)
    gear(0.12, c.rng.randint(6, 9), 0.05, (-0.2, -0.2, Z0 + 0.62), p, t, rot=(math.pi / 2, 0, 0.1), hubm=m)
    C(0.1, 0.03, (0.33, 0.21, Z0 + 0.3), m, t, verts=20, rot=(math.pi / 2, 0, 0)); C(0.075, 0.032, (0.33, 0.21, Z0 + 0.3), c.m.glow(1.2), t, verts=20, rot=(math.pi / 2, 0, 0))
    B((0.015, 0.012, 0.07), (0.33, 0.235, Z0 + 0.32), c.m.stone(), t)
    for i in range(c.rng.randint(2, 3)): C(0.035, 0.22, (-0.1 + 0.12 * i, 0.12, Z0 + 0.52), m, t, verts=10)
    return Z0 + 0.8, 0.5

def t1_orrery(c, t):
    s, p, m = c.m.stone2(), c.m.primary(), c.m.metal()
    C(0.3, 0.12, (0, 0, Z0 + 0.06), s, t, verts=c.pick([6, 8]))
    for i in range(3):
        a = i * 2.094 + 0.4
        pipe((0.28 * math.cos(a), 0.28 * math.sin(a), Z0 + 0.1), (0.05 * math.cos(a), 0.05 * math.sin(a), Z0 + 0.55), 0.02, m, t)
    C(0.03, 0.5, (0, 0, Z0 + 0.4), m, t, verts=8)
    sphere(0.1, (0, 0, Z0 + 0.5), c.m.glow(2.2), t)
    n = c.rng.randint(2, 4)
    for i in range(n):
        R = 0.2 + 0.1 * i; tilt = c.uni(-0.35, 0.35)
        torus(R, 0.012, (0, 0, Z0 + 0.5), m, t, rot=(tilt, c.uni(-0.3, 0.3), 0), seg=40, minor=6)
        a = c.uni(0, 6.28)
        sphere(0.04 + 0.01 * c.rng.random(), (R * math.cos(a), R * math.sin(a) * math.cos(tilt), Z0 + 0.5 + R * math.sin(a) * math.sin(tilt)), [p, c.m.cloth(), c.m.gem()][i % 3], t, seg=12)
    return Z0 + 0.8, 0.5

def t1_foundry(c, t):
    s, p, m = c.m.stone2(), c.m.primary(), c.m.metal()
    B((0.8, 0.5, 0.3), (-0.05, 0, Z0 + 0.15), s, t)
    B((0.84, 0.54, 0.04), (-0.05, 0, Z0 + 0.32), c.m.stone(), t)
    n = c.rng.randint(2, 3); top = 0
    for i in range(n):
        h = c.uni(0.35, 0.65); x = -0.3 + 0.2 * i
        C(0.06, h, (x, -0.1, Z0 + 0.34 + h / 2), p if i % 2 else m, t, verts=12)
        torus(0.065, 0.012, (x, -0.1, Z0 + 0.34 + h), c.m.stone(), t, seg=14, minor=5); top = max(top, 0.34 + h)
        puffs(x, -0.1, Z0 + 0.38 + h, 2, c.m.stone2(), t, c)
    C(0.15, 0.2, (0.28, 0.0, Z0 + 0.43), m, t, verts=16, r2=0.12)
    C(0.13, 0.02, (0.28, 0, Z0 + 0.54), c.m.glow(2.5), t, verts=16)
    pipe((0.1, 0.1, Z0 + 0.32), (0.15, 0.1, Z0 + 0.5), 0.02, m, t)
    B((0.02, 0.3, 0.14), (0.37, 0, Z0 + 0.1), c.m.glow(2), t)
    for i in range(3): B((0.14, 0.08, 0.08), (0.2 - 0.14 * i, 0.38, Z0 + 0.04), c.m.stone() if i % 2 else m, t)
    return Z0 + top, 0.6

def t1_loom(c, t):
    s, p, m = c.m.stone2(), c.m.primary(), c.m.metal()
    wd = c.pick([0.5, 0.6]); h = 0.7
    for sx in (-1, 1):
        for sy in (-1, 1): B((0.05, 0.05, h), (sx * wd * 0.5, sy * 0.2, Z0 + h / 2), s, t)
        B((0.05, 0.5, 0.05), (sx * wd * 0.5, 0, Z0 + h), s, t)
    B((wd + 0.05, 0.05, 0.05), (0, 0.2, Z0 + h), s, t); B((wd + 0.05, 0.05, 0.05), (0, -0.2, Z0 + h), s, t)
    C(0.035, wd + 0.1, (0, 0.2, Z0 + 0.62), m, t, rot=(0, math.pi / 2, 0), verts=8)
    C(0.035, wd + 0.1, (0, -0.2, Z0 + 0.15), m, t, rot=(0, math.pi / 2, 0), verts=8)
    nt = c.rng.randint(10, 14)
    for i in range(nt):
        x = (i / (nt - 1) - 0.5) * wd * 0.9
        B((0.008, 0.008, 0.5), (x, 0.2 - 0.0, Z0 + 0.38), c.m.cloth() if i % 2 else p, t).rotation_euler = (0.0, 0, 0)
        pipe((x, 0.2, Z0 + 0.62), (x, -0.2, Z0 + 0.15), 0.006, c.m.cloth() if i % 2 else p, t)
    for i in range(4): B((wd * 0.9, 0.04, 0.035), (0, -0.2 + 0.0, Z0 + 0.2 + i * 0.045), [p, c.m.secondary()][i % 2], t)
    B((0.12, 0.05, 0.04), (0.05, -0.05, Z0 + 0.4), c.m.glow(), t)
    B((0.14, 0.14, 0.12), (0, -0.4, Z0 + 0.06), s, t)
    return Z0 + h + 0.05, 0.6

def t1_lab(c, t):
    s, p, m = c.m.stone2(), c.m.primary(), c.m.metal()
    B((0.5, 0.4, 0.3), (-0.12, -0.05, Z0 + 0.15), s, t)
    B((0.3, 0.02, 0.15), (0.14, -0.05, Z0 + 0.15), c.m.glow(1.2), t).location = (0.14, 0.16, Z0 + 0.15)
    cone(0.5, 0.2, (-0.12, -0.05, Z0 + 0.4), p, t, verts=4, rot=(0, 0, math.pi / 4)).scale = (0.6, 0.5, 1)
    x, y = 0.22, -0.02
    C(0.12, 0.05, (x, y, Z0 + 0.025), m, t, verts=16)
    C(0.08, 0.5, (x, y, Z0 + 0.3), p, t, verts=16, r2=0.045)
    for i in range(5): torus(0.07 - 0.005 * i, 0.012, (x, y, Z0 + 0.1 + 0.08 * i), m, t, seg=14, minor=5)
    torus(0.1, 0.045, (x, y, Z0 + 0.58), m, t, seg=24, minor=10)
    sphere(0.05, (x, y, Z0 + 0.65), c.m.glow(3), t, seg=12)
    for i in range(c.rng.randint(3, 5)):
        a = i * 1.4 + c.uni(0, 1)
        pts = [(x, y, Z0 + 0.58)]
        for k in range(1, 4): pts.append((x + 0.05 * k * math.cos(a) + c.uni(-0.02, 0.02), y + 0.05 * k * math.sin(a), Z0 + 0.58 - 0.04 * k * (1 + 0.6 * k) + 0.1 + c.uni(-0.02, 0.02)))
        for q in range(3): pipe(pts[q], pts[q + 1], 0.006, c.m.glow(3), t)
    for i in range(2): C(0.06, 0.2, (-0.3 + 0.12 * i, 0.3, Z0 + 0.1), c.m.glass(), t, verts=10)
    return Z0 + 0.7, 0.5

def t1_rocket(c, t):
    s, p, m = c.m.stone2(), c.m.primary(), c.m.metal()
    C(0.4, 0.06, (0, 0, Z0 + 0.03), s, t, verts=c.pick([6, 8]))
    rh = c.uni(0.5, 0.7); rr = c.uni(0.11, 0.15)
    C(rr, rh, (0, 0, Z0 + 0.12 + rh / 2), c.m.cloth(), t, verts=16)
    cone(rr, 0.22, (0, 0, Z0 + 0.12 + rh + 0.11), p, t, verts=16)
    C(0.08, 0.1, (0, 0, Z0 + 0.08), m, t, verts=12, r2=0.11)
    for i in range(c.pick([3, 4])):
        a = 2 * math.pi * i / c.pick([3, 4]) if False else i * (2 * math.pi / 3)
        B((0.02, 0.14, 0.2), (0.15 * math.cos(a), 0.15 * math.sin(a), Z0 + 0.25), p, t, rot=(0, 0, a + math.pi / 2)).location = (0.16 * math.cos(a), 0.16 * math.sin(a), Z0 + 0.25)
    C(0.045, 0.02, (rr - 0.005, 0, Z0 + 0.12 + rh * 0.6), c.m.glow(2), t, verts=12, rot=(0, math.pi / 2, 0))
    torus(rr, 0.01, (0, 0, Z0 + 0.12 + rh * 0.8), m, t, seg=20, minor=5)
    for sx in (-1, 1):
        for sy in (-1, 1): B((0.02, 0.02, 0.8), (-0.3 + sx * 0.04, -0.2 + sy * 0.04, Z0 + 0.4), m, t)
    for k in range(5): B((0.12, 0.12, 0.014), (-0.3, -0.2, Z0 + 0.1 + 0.15 * k), m, t)
    pipe((-0.3, -0.2, Z0 + 0.6), (-0.12, -0.05, Z0 + 0.6), 0.012, m, t)
    return Z0 + 0.12 + rh + 0.22, 0.4

def t1_musicbox(c, t):
    s, p, m = c.m.stone2(), c.m.primary(), c.m.metal()
    B((0.7, 0.5, 0.2), (0, 0, Z0 + 0.1), p, t); B((0.72, 0.52, 0.03), (0, 0, Z0 + 0.2), m, t)
    B((0.7, 0.03, 0.4), (0, -0.25 - 0.2 * math.sin(0.35), Z0 + 0.2 + 0.2 * math.cos(0.35)), c.m.secondary(), t, rot=(0.35, 0, 0))
    C(0.09, 0.36, (-0.1, 0, Z0 + 0.38), m, t, verts=16, rot=(0, math.pi / 2, 0))
    for i in range(14): sphere(0.012, (-0.1 + 0.0, 0, 0), c.m.gem(), t, seg=6).location = (-0.22 + 0.034 * i, 0.09 * math.cos(i * 1.3), Z0 + 0.38 + 0.09 * math.sin(i * 1.3))
    C(0.015, 0.2, (0.22, 0.0, Z0 + 0.3), m, t, verts=8)
    sphere(0.045, (0.22, 0, Z0 + 0.45), c.m.cloth(), t, seg=12); cone(0.07, 0.14, (0.22, 0, Z0 + 0.36), c.m.cloth(), t, verts=12)
    sphere(0.03, (0.22, 0, Z0 + 0.52), c.m.skin(), t, seg=10)
    pipe((0.4, 0.12, Z0 + 0.2), (0.5, 0.12, Z0 + 0.34), 0.012, m, t); sphere(0.03, (0.5, 0.12, Z0 + 0.36), p, t, seg=8)
    gear(0.12, c.rng.randint(8, 12), 0.04, (0.0, 0.26, Z0 + 0.28), m, t, rot=(math.pi / 2, 0, 0), hubm=p)
    cone(0.04, 0.3, (-0.3, 0.1, Z0 + 0.38), m, t, verts=14, r2=0.14, rot=(0, -1.2, 0)) if False else None
    return Z0 + 0.7, 0.55

BUILDERS = {"forge": t1_forge, "observatory": t1_observatory, "airship": t1_airship, "windmill": t1_windmill, "engine": t1_engine,
            "orrery": t1_orrery, "foundry": t1_foundry, "loom": t1_loom, "lab": t1_lab, "rocket": t1_rocket, "musicbox": t1_musicbox}

# ------------------------------------------------------------------ upper tiers (type flavoured)
def tier2(c, t, kind, H, R):
    m, p = c.m.metal(), c.m.primary()
    ang0 = c.uni(0, 6.28)
    for i in range(c.rng.randint(2, 3)):
        a = ang0 + i * 2.1; rr = R * 0.88
        gear(c.uni(0.1, 0.17), c.rng.randint(8, 14), 0.04, (rr * math.cos(a) * 1.0, rr * math.sin(a) * 1.0, Z0 + 0.14), [m, p, c.m.secondary()][i % 3], t, rot=(math.pi / 2, 0, a), hubm=c.m.glow(1.0))
    for i in range(c.rng.randint(2, 3)):
        a = ang0 + 0.9 + i * 2.1; rr = R + 0.12
        x, y = rr * math.cos(a), rr * math.sin(a); h = c.uni(0.15, 0.3)
        pipe((x, y, Z0), (x, y, Z0 + h), 0.025, m, t); pipe((x, y, Z0 + h), (x * 0.6, y * 0.6, Z0 + h + 0.05), 0.025, m, t)
        sphere(0.04, (x, y, Z0 + h), p, t, seg=10)
    if kind == "airship":
        C(0.012, 0.04, (0.2, 0.15, 0.45), m, t, verts=6)
        for sy in (-1, 1):
            C(0.015, 0.05, (0.0, sy * 0.15, 0.46), m, t, verts=8, rot=(math.pi / 2, 0, 0))
            for k in range(3): B((0.1, 0.01, 0.025), (0.0, sy * 0.19, 0.46), c.m.cloth(), t, rot=(k * 1.05, 0, 0))
    elif kind in ("forge", "foundry", "engine", "lab"):
        C(0.04, 0.3, (R * 0.5, -R * 0.7, H * 0.4), m, t, verts=10); sphere(0.06, (R * 0.5, -R * 0.7, H * 0.4 + 0.18), c.m.glow(), t, seg=10)
    elif kind == "windmill":
        for sx in (-1, 1): B((0.1, 0.07, 0.07), (0.27, sx * 0.13, 0.2), p, t)
        B((0.2, 0.2, 0.05), (0.32, 0, 0.1), c.m.stone(), t)
    elif kind == "orrery":
        for i in range(2): sphere(0.03, (0.15 * math.cos(i * 3), 0.15 * math.sin(i * 3), Z0 + 0.5 + 0.1), c.m.gem(), t, seg=8)
        torus(0.34, 0.012, (0, 0, Z0 + 0.5), m, t, rot=(0.25, 0.2, 0), seg=44, minor=6)
        sphere(0.05, (0.34 * math.cos(1), 0.34 * math.sin(1) * 0.97, Z0 + 0.5 + 0.34 * math.sin(1) * 0.25), c.m.glow(), t, seg=10)
    elif kind == "observatory":
        torus(0.31, 0.02, (0, 0, H * 0.5), c.m.gem(), t, seg=24, minor=6)
    else:
        B((0.15, 0.15, 0.02), (0, 0, H + 0.02), m, t)

def tier3(c, t, kind, H, R):
    m, p = c.m.metal(), c.m.primary()
    for i in range(c.rng.randint(2, 3)):
        a = c.uni(0, 6.28); rr = R + 0.18
        x, y = rr * math.cos(a), rr * math.sin(a)
        C(0.04, 0.42, (x, y, Z0 + 0.21), m, t, verts=8)
        sphere(0.08, (x, y, Z0 + 0.5), c.m.glow(2.5), t, seg=14)
        torus(0.1, 0.01, (x, y, Z0 + 0.5), m, t, rot=(0.6, 0.3, 0), seg=20, minor=5)
    nb = 14
    for i in range(nb):
        a = 2 * math.pi * i / nb; sphere(0.02, (0.56 * math.cos(a), 0.56 * math.sin(a), Z0 + 0.03), c.m.glow(2), t, seg=6)
    gear(c.uni(0.2, 0.26), c.rng.randint(14, 22), 0.05, (-R - 0.1, 0.05, Z0 + 0.3), m, t, rot=(0, math.pi / 2, 0), hubm=c.m.glow(1.5))
    gear(c.uni(0.1, 0.14), c.rng.randint(8, 12), 0.05, (-R - 0.1, 0.05 + 0.3, Z0 + 0.2), p, t, rot=(0, math.pi / 2, 0.2), hubm=m)
    if kind == "airship":
        for sx in (-1, 1): C(0.03, 0.1, (0.1, sx * 0.3, 0.7), m, t, verts=8, rot=(math.pi / 2, 0, 0)); 
        for sx in (-1, 1): sphere(0.04, (0.1, sx * 0.36, 0.7), c.m.glow(2), t, seg=8)
    if kind == "rocket":
        for sx in (-1, 1): C(0.05, 0.4, (0.12 * sx, 0.12, Z0 + 0.35), c.m.cloth(), t, verts=10)
    if kind == "windmill":
        sphere(0.06, (0.33, 0, H - 0.35), c.m.glow(2.5), t, seg=10)

def tier4(c, t, kind, H, R):
    m, p, cl = c.m.metal(), c.m.primary(), c.m.cloth()
    n = c.rng.randint(3, 4)
    for i in range(n):
        a = 2 * math.pi * i / n + 0.8; rr = R + 0.22
        flag(rr * math.cos(a), rr * math.sin(a), Z0, c.uni(0.55, 0.8), m, [cl, p, c.m.secondary()][i % 3], t, c)
    zc = H * 0.85
    torus(R * 0.95, 0.018, (0, 0, zc), m, t, rot=(0.35, 0.15, 0), seg=48, minor=8)
    for i in range(8):
        a = 2 * math.pi * i / 8
        x, y = R * 0.95 * math.cos(a), R * 0.95 * math.sin(a)
        # position on tilted ring approx
        sphere(0.035, (x, y * math.cos(0.35), zc + y * math.sin(0.35)), c.m.glow(2.5) if i % 2 else c.m.gem(1.8), t, seg=8)
    for sy in (-1, 1):
        for k in range(c.rng.randint(3, 4)):
            B((0.35, 0.02, 0.07 + 0.01 * k), (-0.1 * k, sy * (R + 0.05), Z0 + 0.45 + 0.07 * k), [m, p][k % 2], t, rot=(0, 0.15 - 0.1 * k, 0.1 * sy))
    if kind in ("forge", "foundry"):
        puffs(0.0, 0.0, H + 0.1, 3, c.m.stone2(), t, c)
    if kind == "airship":
        for sx in (-1, 1): sphere(0.12, (0.0, sx * 0.4, 0.55), p, t, scale=(1.3, 0.6, 0.6), seg=12)

def tier5(c, t, kind, H, R):
    m, p, g = c.m.metal(), c.m.primary(), c.m.gem(2.5)
    zt = H + 0.04
    style = {"forge": "flame", "foundry": "flame", "observatory": "gyro", "orrery": "gyro", "lab": "gyro", "airship": "wings",
             "windmill": "wings", "rocket": "wings", "musicbox": "wings", "loom": "wings", "engine": "crown"}[kind]
    if style == "flame":
        for i in range(5):
            cone(0.14 - 0.02 * i, 0.22, (0, 0, zt + 0.1 + 0.17 * i), c.m.glow(2 + i * 0.4), t, verts=8, r2=0.0)
        gem_mesh(0.1, (0, 0, zt + 0.95), g, t, stretch=1.8)
    elif style == "gyro":
        for i in range(3):
            torus(0.2 + 0.07 * i, 0.016, (0, 0, zt + 0.3), [m, c.m.glow(2.5), m][i], t, rot=(i * 1.05, i * 0.6, 0), seg=36, minor=6)
        gem_mesh(0.11, (0, 0, zt + 0.3), g, t, stretch=1.7)
    elif style == "wings":
        for sy in (-1, 1):
            for k in range(5):
                L = 0.5 - 0.06 * k
                B((0.03, L, 0.07), (0, sy * (0.13 + L / 2 * 0.9), zt - 0.05 + 0.07 * k), [m, c.m.glow(1.5)][k % 2], t, rot=(sy * (0.5 - 0.08 * k), 0, 0))
        torus(0.2, 0.02, (0, 0, zt + 0.35), c.m.glow(2.5), t, rot=(1.57, 0, 0), seg=32, minor=8)
        gem_mesh(0.09, (0, 0, zt + 0.35), g, t, stretch=1.5)
    else:
        n = c.rng.randint(7, 9)
        for i in range(n):
            a = 2 * math.pi * i / n
            cone(0.035, 0.2 + 0.06 * (i % 2), (0.2 * math.cos(a), 0.2 * math.sin(a), zt + 0.08), m, t, verts=6)
        torus(0.2, 0.018, (0, 0, zt), m, t, seg=30, minor=6)
        gem_mesh(0.14, (0, 0, zt + 0.35), g, t, stretch=1.8)
    for i in range(6):
        a = 2 * math.pi * i / 6
        gem_mesh(0.035, (0.45 * math.cos(a), 0.45 * math.sin(a), 0.5 + 0.12 * math.sin(a * 2)), c.m.gem(2.2), t)
    for sx in (-1, 1):
        C(0.04, 0.5, (0.0, sx * (R + 0.2), Z0 + 0.25), m, t, verts=10)
        sphere(0.07, (0.0, sx * (R + 0.2), Z0 + 0.55), g, t, seg=10)
    gear(0.32, 24, 0.05, (0, 0.0, 0.02), m, t).scale = (1.9, 1.9, 1.0)
    torus(0.62, 0.02, (0, 0, Z0 + 0.04), c.m.glow(2.0), t, seg=48, minor=8)

def build(c):
    kind = KINDS[c.seed % len(KINDS)]
    r = c.root("machine_" + kind)
    r.rotation_euler = (0, 0, 0.5 + (1.0 if kind in ('airship', 'loom', 'foundry') else 0))
    ts = [c.tier(i) for i in range(1, 6)]
    base(c, ts[0], kind)
    H, R = BUILDERS[kind](c, ts[0])
    tier2(c, ts[1], kind, H, R)
    tier3(c, ts[2], kind, H, R)
    tier4(c, ts[3], kind, H, R)
    tier5(c, ts[4], kind, H, R)
    # drop the mis-scaled placeholder gear base from tier5 if it overshoots: nothing to do

looks.run("machines", "world", build, NOUNS, default_seeds=range(0, 30), tags=("machine", "craft"))
