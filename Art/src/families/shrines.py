import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from looks import *
import looks

NOUNS = ["Shrine", "Temple", "Pagoda", "Ziggurat", "Sanctum", "Altar", "Pyramid", "Cloister"]
PI = math.pi


# ---------------- small helpers ----------------
def bx(size, loc, mat, par, bevel=None, rot=(0, 0, 0)):
    if bevel is None: bevel = 0.006 if max(size) > 0.25 else 0.0
    return box(size, loc, mat, par, bevel=bevel, rot=rot)

def mk(verts, faces, loc, mat, par, name="m"):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if mat: me.materials.append(mat)
    if par: o.parent = par
    return o

def lathe(profile, n, mat, par, loc=(0, 0, 0), rot=PI / 4, cap=True):
    """Revolve (r,z) profile with n sides. r==0 makes a single apex vertex."""
    verts, idx = [], []
    for r, z in profile:
        if r < 1e-6:
            idx.append([len(verts)]); verts.append((0, 0, z))
        else:
            ids = []
            for k in range(n):
                a = rot + 2 * PI * k / n
                ids.append(len(verts)); verts.append((r * math.cos(a), r * math.sin(a), z))
            idx.append(ids)
    faces = []
    for i in range(len(profile) - 1):
        a, b = idx[i], idx[i + 1]
        for k in range(n):
            k2 = (k + 1) % n
            if len(a) == 1 and len(b) == 1: continue
            if len(b) == 1: faces.append((a[k], a[k2], b[0]))
            elif len(a) == 1: faces.append((a[0], b[k2], b[k]))
            else: faces.append((a[k], a[k2], b[k2], b[k]))
    if cap and len(idx[0]) > 1: faces.append(tuple(reversed(idx[0])))
    return mk(verts, faces, loc, mat, par, "lathe")

def roof(Rc, h, curve, mat, par, loc, n=4, lip=0.04, rot=PI / 4):
    """Curved pagoda-style roof: upturned eaves, concave slope to the ridge."""
    p = 1.0 + curve
    prof = [(Rc, lip), (Rc * 0.94, 0.0)]
    for i in range(1, 6):
        t = i / 6.0
        prof.append((Rc * 0.94 * (1 - t), h * (t ** p)))
    prof.append((0, h))
    return lathe(prof, n, mat, par, loc, rot)

def prism(pts, depth, loc, mat, par):
    """Extrude a convex 2D polygon (x,z) along y."""
    n = len(pts); d = depth / 2
    v = [(x, -d, z) for x, z in pts] + [(x, d, z) for x, z in pts]
    f = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        f.append((i, j, n + j, n + i))
    return mk(v, f, loc, mat, par, "prism")

def toro_lantern(c, x, y, par, s=1.0, glow=True):
    m = c.m
    cyl(0.022 * s, 0.09 * s, (x, y, 0.045 * s), m.stone2(), par, verts=8, bevel=0)
    bx((0.07 * s, 0.07 * s, 0.014 * s), (x, y, 0.097 * s), m.stone(), par, bevel=0)
    bx((0.05 * s, 0.05 * s, 0.05 * s), (x, y, 0.13 * s), m.glow(2.2) if glow else m.stone2(), par, bevel=0)
    cone(0.06 * s, 0.05 * s, (x, y, 0.18 * s), m.primary(), par, verts=4, r2=0.0, rot=(0, 0, PI / 4))
    sphere(0.012 * s, (x, y, 0.21 * s), m.metal(), par, seg=8)

def finial(c, x, y, z, par, h=0.2, rings=3, gem=True):
    m = c.m
    cyl(0.014, h, (x, y, z + h / 2), m.metal(), par, verts=8, bevel=0)
    for i in range(rings):
        torus(0.04 - 0.008 * i, 0.007, (x, y, z + h * (0.2 + 0.2 * i)), m.metal(), par, seg=14, minor=5)
    if gem: gem_mesh(0.035, (x, y, z + h + 0.03), m.gem(), par, stretch=1.7)

def door(c, par, x, y, z, rotz, w=0.1, h=0.16):
    o = bx((0.03, w, h), (x, y, z), c.m.glow(1.6), par, bevel=0)
    o.rotation_euler = (0, 0, rotz)

def steps_round(c, par, r, n, h, mat=None):
    z = 0
    for i in range(n):
        cyl(r - i * 0.06, h, (0, 0, z + h / 2), mat or (c.m.stone() if i % 2 == 0 else c.m.stone2()), par, verts=20, bevel=0)
        z += h
    return z

def steps_sq(c, par, w, n, h, shrink=0.08, d=None):
    z = 0
    d = d or w
    for i in range(n):
        bx((w - i * shrink, d - i * shrink, h), (0, 0, z + h / 2), c.m.stone() if i % 2 == 0 else c.m.stone2(), par)
        z += h
    return z


# ---------------- sub-types ----------------
# each returns (circumradius, height)

def pagoda(c, t1, t2):
    m = c.m; n = c.rng.randint(3, 5); curve = c.uni(0.5, 1.1)
    z = steps_sq(c, t1, 0.95, 2, 0.06, 0.1)
    unit = 0.62 / n
    w = 0.6
    for i in range(n):
        bh = unit * 0.55
        bx((w, w, bh), (0, 0, z + bh / 2), m.secondary() if i % 2 == 0 else m.stone2(), t1)
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl(0.022, bh, (sx * w / 2, sy * w / 2, z + bh / 2), m.primary(), t1, verts=8, bevel=0)
        if i == 0: door(c, t1, w / 2 + 0.005, 0, z + 0.07, 0, 0.1, 0.12)
        else: bx((0.02, w * 0.4, bh * 0.5), (w / 2 + 0.003, 0, z + bh / 2), m.glow(1.4), t1, bevel=0)
        rh = unit * 0.5 + 0.03
        roof(w * 0.95, rh, curve, m.primary(), t1, (0, 0, z + bh))
        z += bh + rh * 0.55
        w *= 0.82
    finial(c, 0, 0, z + 0.02, t1, 0.22)
    # t2: skirt roof around the bottom with pillars
    z0 = 0.12
    roof(0.7, 0.07, curve, m.primary(), t2, (0, 0, z0 + 0.03))
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(0.025, 0.1, (sx * 0.4, sy * 0.4, z0 + 0.05), m.stone2(), t2, verts=8, bevel=0)
    return 0.7, z + 0.3

def ziggurat(c, t1, t2):
    m = c.m; n = c.rng.randint(4, 6); th = 0.7 / n; z = 0; w = 0.98
    for i in range(n):
        bx((w, w, th), (0, 0, z + th / 2), m.stone() if i % 2 == 0 else m.stone2(), t1)
        bx((w + 0.01, w + 0.01, th * 0.18), (0, 0, z + th * 0.9), m.secondary(), t1, bevel=0)
        z += th; w *= 0.82
    # front ramp
    prism([(0.0, 0.0), (0.0, 0), (-0.0, 0)][:0] or [(0.0, 0.0), (0.0, 0.7 - th), (-0.0, 0.7 - th)][:0] or
          [(0.0, 0.0), (0.42, 0.0), (0.0, 0.7 - th)], 0.14, (0.0, 0, 0), m.stone2(), t1).location = (0.49, 0, 0)
    # temple on top
    bx((w * 0.9, w * 0.9, 0.14), (0, 0, z + 0.07), m.secondary(), t1)
    door(c, t1, w * 0.45 + 0.003, 0, z + 0.06, 0, 0.08, 0.1)
    roof(w * 0.78, 0.12, c.uni(0.3, 0.8), m.primary(), t1, (0, 0, z + 0.14))
    gem_mesh(0.045, (0, 0, z + 0.3), m.gem(), t1)
    # t2: corner mini towers
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx((0.14, 0.14, 0.14), (sx * 0.55, sy * 0.55, 0.07), m.stone2(), t2)
            bx((0.1, 0.1, 0.1), (sx * 0.55, sy * 0.55, 0.19), m.stone(), t2)
            gem_mesh(0.03, (sx * 0.55, sy * 0.55, 0.3), m.gem(), t2)
    return 0.78, z + 0.32

def pyramid(c, t1, t2):
    m = c.m
    z = steps_sq(c, t1, 1.0, 1, 0.07, 0.0)
    lathe([(0.66, z), (0.0, z + 0.7)], 4, m.stone2(), t1, (0, 0, 0))
    lathe([(0.44, z + 0.22), (0.0, z + 0.7)], 4, m.stone(), t1, (0, 0, 0.0), rot=PI / 4 + 0.0)  # inner shadow band
    # ridges (bands) of metal
    nb = c.rng.randint(2, 4)
    for i in range(nb):
        t = (i + 1) / (nb + 1)
        lathe([(0.67 * (1 - t) + 0.01, z + 0.7 * t), (0.66 * (1 - t) - 0.01, z + 0.7 * t + 0.02)], 4, m.secondary(), t1, cap=False)
    door(c, t1, 0.33, 0, z + 0.09, 0, 0.12, 0.17)
    lathe([(0.1, z + 0.62), (0.0, z + 0.82)], 4, m.metal(), t1)
    gem_mesh(0.04, (0, 0, z + 0.9), m.gem(), t1)
    # t2: flanking small pyramids and obelisks
    for sy in (-1, 1):
        lathe([(0.17, 0.0), (0.0, 0.3)], 4, m.stone2(), t2, (0.55, sy * 0.45, 0))
        bx((0.06, 0.06, 0.36), (0.6, sy * 0.1, 0.18), m.stone(), t2, bevel=0)
        lathe([(0.04, 0.36), (0.0, 0.43)], 4, m.metal(), t2, (0.6, sy * 0.1, 0))
    return 0.85, z + 0.95

def greek(c, t1, t2):
    m = c.m; nf = c.pick([4, 6]); ns = c.rng.randint(3, 5)
    z = steps_sq(c, t1, 1.0, 2, 0.05, 0.08, 0.72)
    W, D = 0.72, 0.5; ch = 0.44
    bx((0.52, 0.28, ch), (0, 0, z + ch / 2), m.stone2(), t1)
    door(c, t1, 0, 0.141, z + 0.1, PI / 2, 0.09, 0.15)
    xs = [-W / 2 + W * i / (nf - 1) for i in range(nf)]
    ys = [-D / 2 + D * i / (ns + 1) for i in range(ns + 2)]
    pos = [(x, sy * D / 2) for x in xs for sy in (-1, 1)] + [(sx * W / 2, y) for y in ys[1:-1] for sx in (-1, 1)]
    for x, y in pos:
        cyl(0.034, ch, (x, y, z + ch / 2), m.stone2(), t1, verts=10, bevel=0)
        bx((0.085, 0.085, 0.025), (x, y, z + ch + 0.012), m.metal(), t1, bevel=0)
    eh = 0.07
    bx((W + 0.14, D + 0.14, eh), (0, 0, z + ch + 0.025 + eh / 2), m.stone(), t1)
    bx((W + 0.15, D + 0.15, 0.015), (0, 0, z + ch + 0.025 + eh * 0.8), m.metal(), t1, bevel=0)
    zt = z + ch + 0.025 + eh
    prism([(-(W + 0.14) / 2, 0), ((W + 0.14) / 2, 0), (0, 0.17)], D + 0.14, (0, 0, zt), m.primary(), t1)
    # rotate gable so ridge runs along x? keep pediment facing +x
    gem_mesh(0.03, (0, 0, zt + 0.21), m.gem(), t1)
    # t2: braziers + side urns
    for sy in (-1, 1):
        cyl(0.04, 0.12, (0.62, sy * 0.3, 0.06), m.stone2(), t2, verts=10, bevel=0)
        sphere(0.045, (0.62, sy * 0.3, 0.16), m.glow(2.5), t2, seg=10)
    return 0.72, zt + 0.22

def dome(c, t1, t2):
    m = c.m
    z = steps_round(c, t1, 0.52, 2, 0.05)
    dh = 0.28
    cyl(0.33, dh, (0, 0, z + dh / 2), m.stone2(), t1, verts=20, bevel=0)
    door(c, t1, 0.33, 0, z + 0.09, 0, 0.1, 0.15)
    nc = c.pick([8, 10, 12])
    for i in range(nc):
        a = 2 * PI * i / nc
        cyl(0.025, dh, (0.43 * math.cos(a), 0.43 * math.sin(a), z + dh / 2), m.stone(), t1, verts=8, bevel=0)
    cyl(0.48, 0.045, (0, 0, z + dh + 0.022), m.metal(), t1, verts=24, bevel=0)
    zt = z + dh + 0.045
    sphere(0.4, (0, 0, zt), m.primary(), t1, scale=(1, 1, c.uni(0.8, 1.15)), seg=24)
    hz = zt + 0.4 * 1.0
    finial(c, 0, 0, hz - 0.02, t1, 0.18, 2)
    # t2: four small domes on pedestals
    for k in range(4):
        a = PI / 4 + k * PI / 2
        x, y = 0.66 * math.cos(a), 0.66 * math.sin(a)
        cyl(0.07, 0.2, (x, y, 0.1), m.stone2(), t2, verts=12, bevel=0)
        sphere(0.085, (x, y, 0.2), m.primary(), t2, seg=14)
        gem_mesh(0.02, (x, y, 0.32), m.gem(), t2)
    return 0.72, hz + 0.2

def torii(c, t1, t2):
    m = c.m
    bx((1.0, 0.8, 0.05), (0, 0, 0.025), m.stone(), t1)
    bx((0.9, 0.2, 0.02), (0.0, 0, 0.055), m.stone2(), t1, bevel=0)
    # hall at the back
    bx((0.3, 0.34, 0.16), (-0.3, 0, 0.13), m.secondary(), t1)
    door(c, t1, -0.145, 0, 0.12, 0, 0.1, 0.1)
    roof(0.34, 0.14, c.uni(0.5, 1.0), m.primary(), t1, (-0.3, 0, 0.21))
    gem_mesh(0.025, (-0.3, 0, 0.4), m.gem(), t1)
    gates = c.rng.randint(1, 3)
    for g in range(gates):
        x = 0.36 - g * 0.17
        s = 1.0 - g * 0.1
        hh = 0.62 * s; ww = 0.5 * s
        for sy in (-1, 1):
            cyl(0.03 * s, hh, (x, sy * ww / 2, 0.05 + hh / 2), m.primary(), t1, verts=10, bevel=0)
        bx((0.04, ww * 0.95, 0.03), (x, 0, 0.05 + hh * 0.75), m.primary(), t1, bevel=0)
        bx((0.06, ww * 1.35, 0.045), (x, 0, 0.05 + hh + 0.01), m.stone(), t1, bevel=0)
        for sy in (-1, 1):
            bx((0.06, 0.14 * s, 0.045), (x, sy * ww * 0.68, 0.05 + hh + 0.035), m.stone(), t1, bevel=0, rot=(sy * 0.35, 0, 0))
        bx((0.07, ww * 1.1, 0.025), (x, 0, 0.05 + hh + 0.047), m.primary(), t1, bevel=0)
    for i in range(c.rng.randint(1, 2)):
        for sy in (-1, 1):
            toro_lantern(c, 0.05 - i * 0.2, sy * 0.25, t1, 1.0)
    # t2: low fence around the hall + extra lanterns
    for k in range(7):
        y = -0.27 + k * 0.09
        cyl(0.012, 0.09, (-0.5 + 0.02, y, 0.095), m.primary(), t2, verts=6, bevel=0)
    bx((0.02, 0.56, 0.015), (-0.48, 0, 0.12), m.primary(), t2, bevel=0)
    return 0.62, 0.7

def cloister(c, t1, t2):
    m = c.m
    bx((1.0, 1.0, 0.04), (0, 0, 0.02), m.stone2(), t1)
    # walls, front (+x) gap for the gate
    wh = 0.2
    for sy in (-1, 1):
        bx((0.8, 0.07, wh), (0, sy * 0.46, 0.04 + wh / 2), m.stone(), t1)
        bx((0.07, 0.34, wh), (-0.46, sy * 0.25, 0.04 + wh / 2), m.stone(), t1)
        bx((0.07, 0.3, wh), (0.46, sy * 0.3, 0.04 + wh / 2), m.stone(), t1)
    nc = c.rng.randint(3, 5)
    for sy in (-1, 1):
        for i in range(nc):
            x = -0.3 + 0.6 * i / (nc - 1)
            cyl(0.02, 0.2, (x, sy * 0.38, 0.14), m.stone2(), t1, verts=8, bevel=0)
    bx((0.7, 0.14, 0.03), (0, -0.39, 0.255), m.primary(), t1, bevel=0)
    bx((0.7, 0.14, 0.03), (0, 0.39, 0.255), m.primary(), t1, bevel=0)
    # corner towers
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx((0.17, 0.17, 0.3), (sx * 0.46, sy * 0.46, 0.19), m.stone2(), t1)
            roof(0.17, 0.12, c.uni(0.4, 0.9), m.primary(), t1, (sx * 0.46, sy * 0.46, 0.34))
            sphere(0.02, (sx * 0.46, sy * 0.46, 0.47), m.metal(), t1, seg=8)
    # gate arch
    for sy in (-1, 1):
        bx((0.08, 0.06, 0.28), (0.46, sy * 0.1, 0.18), m.stone(), t1, bevel=0)
    bx((0.09, 0.26, 0.05), (0.46, 0, 0.34), m.primary(), t1, bevel=0)
    # central fountain / pavilion
    cyl(0.14, 0.07, (0, 0, 0.075), m.stone(), t1, verts=14, bevel=0)
    cyl(0.1, 0.02, (0, 0, 0.115), m.glow(1.8), t1, verts=14, bevel=0)
    cyl(0.025, 0.2, (0, 0, 0.2), m.stone2(), t1, verts=8, bevel=0)
    sphere(0.05, (0, 0, 0.32), m.glow(2.2), t1, seg=10)
    # t2: tall spires on the towers
    for sx in (-1, 1):
        for sy in (-1, 1):
            cone(0.05, 0.22, (sx * 0.46, sy * 0.46, 0.57), m.primary(), t2, verts=8, r2=0.0)
            gem_mesh(0.025, (sx * 0.46, sy * 0.46, 0.73), m.gem(), t2)
    return 0.75, 0.75

def altar(c, t1, t2):
    m = c.m
    z = steps_round(c, t1, 0.5, 3, 0.05)
    bx((0.46, 0.3, 0.16), (0, 0, z + 0.08), m.stone2(), t1)
    bx((0.5, 0.34, 0.03), (0, 0, z + 0.175), m.metal(), t1, bevel=0)
    bx((0.34, 0.2, 0.02), (0, 0, z + 0.2), m.glow(1.6), t1, bevel=0)
    sphere(0.07, (0, 0, z + 0.3), m.glow(2.5), t1, scale=(1, 1, 1.5), seg=12)
    n = c.rng.randint(4, 6); ph = c.uni(0.45, 0.6)
    for i in range(n):
        a = 2 * PI * i / n + PI / n
        x, y = 0.42 * math.cos(a), 0.42 * math.sin(a)
        cyl(0.04, ph, (x, y, z + ph / 2), m.stone(), t1, verts=8, bevel=0)
        cyl(0.055, 0.03, (x, y, z + 0.015), m.stone2(), t1, verts=8, bevel=0)
        cyl(0.055, 0.035, (x, y, z + ph + 0.015), m.metal(), t1, verts=8, bevel=0)
        gem_mesh(0.035, (x, y, z + ph + 0.09), m.gem(), t1)
    # t2: gold ring linking the pillars
    torus(0.42, 0.014, (0, 0, z + ph), m.metal(), t2, seg=40, minor=6)
    torus(0.42, 0.01, (0, 0, z + ph * 0.55), m.glow(2.0), t2, seg=40, minor=6)
    return 0.55, z + ph + 0.15

def stupa(c, t1, t2):
    m = c.m
    z = steps_round(c, t1, 0.52, 2, 0.06)
    cyl(0.4, 0.06, (0, 0, z + 0.03), m.secondary(), t1, verts=20, bevel=0); z += 0.06
    sphere(0.34, (0, 0, z), m.stone2(), t1, scale=(1, 1, 0.85), seg=22)
    for k in range(4):
        a = k * PI / 2
        o = sphere(0.045, (0.33 * math.cos(a), 0.33 * math.sin(a), z + 0.1), m.glow(1.8), t1, scale=(0.6, 0.6, 1.1), seg=8)
    zh = z + 0.34 * 0.85
    bx((0.2, 0.2, 0.1), (0, 0, zh + 0.04), m.stone(), t1)
    bx((0.22, 0.22, 0.02), (0, 0, zh + 0.1), m.metal(), t1, bevel=0)
    zz = zh + 0.11
    nd = c.rng.randint(5, 9)
    for i in range(nd):
        r = 0.095 - i * (0.07 / nd)
        cyl(r, 0.035, (0, 0, zz + 0.0175 + i * 0.04), m.primary() if i % 2 else m.metal(), t1, verts=12, bevel=0)
    zt = zz + nd * 0.04
    sphere(0.03, (0, 0, zt + 0.02), m.metal(), t1, seg=10)
    gem_mesh(0.03, (0, 0, zt + 0.08), m.gem(), t1)
    # t2: four miniature stupas
    for k in range(4):
        a = PI / 4 + k * PI / 2
        x, y = 0.6 * math.cos(a), 0.6 * math.sin(a)
        cyl(0.09, 0.05, (x, y, 0.025), m.stone(), t2, verts=12, bevel=0)
        sphere(0.07, (x, y, 0.05), m.stone2(), t2, scale=(1, 1, 0.9), seg=12)
        cone(0.03, 0.14, (x, y, 0.17), m.metal(), t2, verts=8)
    return 0.7, zt + 0.1

def mausoleum(c, t1, t2):
    m = c.m
    z = steps_sq(c, t1, 1.0, 3, 0.04, 0.1, 0.84)
    bw, bd, bh = 0.62, 0.5, 0.36
    bx((bw, bd, bh), (0, 0, z + bh / 2), m.stone2(), t1)
    bx((bw + 0.06, bd + 0.06, 0.04), (0, 0, z + bh + 0.02), m.metal(), t1, bevel=0)
    bx((bw + 0.05, bd + 0.05, 0.05), (0, 0, z + bh / 2 + 0.0), m.secondary(), t1, bevel=0)
    door(c, t1, bw / 2 + 0.004, 0, z + 0.1, 0, 0.16, 0.2)
    cyl(0.08, 0.02, (bw / 2 + 0.004, 0, z + 0.2), m.glow(1.6), t1, verts=12, bevel=0, rot=(0, PI / 2, 0))
    zt = z + bh + 0.04
    cyl(0.2, 0.08, (0, 0, zt + 0.04), m.stone(), t1, verts=18, bevel=0)
    sphere(0.22, (0, 0, zt + 0.08), m.primary(), t1, scale=(1, 1, 1.0), seg=22)
    finial(c, 0, 0, zt + 0.28, t1, 0.12, 2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cone(0.035, 0.1, (sx * 0.3, sy * 0.24, zt + 0.07), m.primary(), t1, verts=8)
    # t2: four tall minarets at the corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.52, sy * 0.44
            cyl(0.045, 0.6, (x, y, 0.3), m.stone2(), t2, verts=12, bevel=0)
            cyl(0.06, 0.03, (x, y, 0.45), m.metal(), t2, verts=12, bevel=0)
            cyl(0.06, 0.03, (x, y, 0.6), m.metal(), t2, verts=12, bevel=0)
            sphere(0.06, (x, y, 0.62), m.primary(), t2, seg=12)
            gem_mesh(0.02, (x, y, 0.74), m.gem(), t2)
    return 0.85, zt + 0.5


SUBTYPES = [pagoda, ziggurat, pyramid, greek, dome, torii, cloister, altar, stupa, mausoleum]


# ---------------- generic grandeur ----------------
def build(c):
    c.root("shrine")
    t1, t2, t3, t4, t5 = [c.tier(i) for i in range(1, 6)]
    m = c.m
    sub = SUBTYPES[(c.seed + c.seed // 10) % 10]
    Rc, H = sub(c, t1, t2)
    H = max(H, 0.8)

    # t2: lantern ring and a gold ground ring
    nl = c.pick([6, 8, 10])
    rl = Rc + 0.07
    for i in range(nl):
        a = 2 * PI * i / nl
        toro_lantern(c, rl * math.cos(a), rl * math.sin(a), t2, 1.0)
    torus(rl - 0.1, 0.012, (0, 0, 0.012), m.metal(), t2, seg=48, minor=6)

    # t3: banners on poles + gold gems on stands + second inner trim
    nb = c.pick([4, 4, 6])
    rb = Rc + 0.15
    bh = 0.5 + 0.15 * c.rng.random()
    for i in range(nb):
        a = 2 * PI * i / nb + PI / nb
        x, y = rb * math.cos(a), rb * math.sin(a)
        cyl(0.012, bh, (x, y, bh / 2), m.metal(), t3, verts=8, bevel=0)
        sphere(0.022, (x, y, bh + 0.01), m.metal(), t3, seg=8)
        b = bx((0.012, 0.07, bh * 0.45), (x, y, bh * 0.7), m.cloth() if i % 2 else m.secondary(), t3, bevel=0)
        b.rotation_euler = (0, 0, a)
        b.location = (x - 0.0, y, bh * 0.72)
        bx((0.012, 0.075, 0.02), (x, y, bh * 0.49), m.metal(), t3, bevel=0).rotation_euler = (0, 0, a)
    for i in range(nl):
        a = 2 * PI * (i + 0.5) / nl
        r2 = rl + 0.06
        gem_mesh(0.03, (r2 * math.cos(a), r2 * math.sin(a), 0.05), m.gem(), t3, stretch=1.4)
    torus(rb + 0.05, 0.012, (0, 0, 0.012), m.metal(), t3, seg=48, minor=6)

    # t4: rune circle on the ground + orbiting floating gems
    rune_ring(rb + 0.1, 14, 0.05, 0.012, m.glow(2.2), t4, tilt=-PI / 2)
    torus(rb + 0.17, 0.01, (0, 0, 0.01), m.glow(2.0), t4, seg=56, minor=6)
    ng = c.rng.randint(7, 10)
    ro = Rc + 0.05
    for i in range(ng):
        a = 2 * PI * i / ng + 0.3
        z = 0.15 + (H - 0.1) * (i / max(1, ng - 1)) * c.uni(0.7, 1.0)
        gem_mesh(c.uni(0.03, 0.05), (ro * math.cos(a), ro * math.sin(a), z), m.gem(1.6), t4, stretch=1.7)
        sphere(0.012, (ro * math.cos(a), ro * math.sin(a), z - 0.07), m.glow(2.0), t4, seg=6)
    torus(Rc * 0.8, 0.012, (0, 0, H * 0.45), m.glow(1.5), t4, seg=44, minor=6, rot=(0.25, 0.15, 0))

    # t5: legendary: halo, floating crown, light pillars
    hz = H + 0.26
    az = math.radians(35) + PI / 2
    torus(0.3, 0.018, (0, 0, hz), m.metal(), t5, rot=(PI / 2, 0, az), seg=56, minor=8)
    torus(0.24, 0.008, (0, 0, hz), m.glow(2.6), t5, rot=(PI / 2, 0, az), seg=56, minor=6)
    for i in range(12):
        a = 2 * PI * i / 12
        cone(0.016, 0.07, (0.13 * math.cos(a), 0.13 * math.sin(a), hz - 0.06), m.metal(), t5, verts=6, r2=0.0)
    torus(0.13, 0.014, (0, 0, hz - 0.1), m.metal(), t5, seg=24, minor=6)
    gem_mesh(0.085, (0, 0, hz + 0.02), m.gem(2.4), t5, stretch=1.8)
    for i in range(nb):
        a = 2 * PI * i / nb + PI / nb
        x, y = rb * math.cos(a), rb * math.sin(a)
        cyl(0.016, 0.75, (x, y, 0.4), m.glow(1.4, ) if False else m.glass(0.35), t5, verts=8, bevel=0)
        gem_mesh(0.04, (x, y, 0.82), m.gem(2.0), t5, stretch=1.7)
    torus(rb + 0.23, 0.016, (0, 0, 0.014), m.metal(), t5, seg=64, minor=6)

looks.run("shrines", "world", build, NOUNS, default_seeds=range(0, 30), tags=("shrine", "temple"))
