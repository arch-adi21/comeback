"""Spirits: cute non-human companions (18 sub-types, 5 evolution stages). Original, procedural, CC0."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from looks import *
import looks

def V(*a):
    return Vector(a[0] if len(a) == 1 else a)
Z0 = 0.10
TAU = math.pi * 2

# ---------------- helpers ----------------
def S(r, loc, mat, p, sc=(1, 1, 1), seg=None, rot=None):
    if seg is None: seg = 20 if r > 0.15 else (12 if r > 0.06 else 8)
    o = sphere(r, (0, 0, 0), mat, p, scale=sc, seg=seg)
    if rot: o.rotation_euler = rot
    o.location = V(loc)
    return o

def aim(o, d): o.rotation_euler = V(d).normalized().to_track_quat('Z', 'Y').to_euler()

def spike(r, h, base, d, mat, p, verts=10):
    d = V(d).normalized(); o = cone(r, h, V(base) + d * h / 2, mat, p, verts=verts); aim(o, d); return o

def rod(r, L, base, d, mat, p):
    d = V(d).normalized(); o = cyl(r, L, V(base) + d * L / 2, mat, p, verts=6, bevel=0); aim(o, d); return o

def ell(base, d, L, w, mat, p, flat=1.0, seg=10):
    d = V(d).normalized(); o = S(1, V(base) + d * L / 2, mat, p, (w * flat, w, L / 2), seg=seg); aim(o, d); return o

def chain(p, pts, rs, mat):
    for q, r in zip(pts, rs): S(r, q, mat, p)

def eyes(K, p, hc, hr, spread=0.45, up=0.12, size=0.23, mat=None, blush=True):
    hc = V(hc)
    for s in (-1, 1):
        d = V(1, s * spread, up).normalized(); pos = hc + d * hr * 0.93; r = hr * size
        S(r, pos, mat or K["eye"], p, (0.55, 1, 1.2), seg=12)
        S(r * 0.34, pos + V(r * 0.32, -s * r * 0.05, r * 0.42), K["white"], p, seg=8)
        if blush:
            d2 = V(1, s * 0.78, -0.25).normalized()
            S(hr * 0.12, hc + d2 * hr * 0.95, K["blush"], p, (0.35, 1, 0.7), seg=8)
    for y in (-0.09, 0, 0.09):
        z = -0.37 + 0.07 * (1 - (y / 0.09) ** 2) * 0.0 - (0.05 if y == 0 else 0)
        S(hr * 0.03, hc + V(1, y, z).normalized() * hr * 0.97, K["eye"], p, seg=6)

def nose(K, p, hc, hr, dz=-0.2, mat=None):
    S(hr * 0.1, V(hc) + V(1, 0, dz).normalized() * hr * 0.99, mat or K["eye"], p, (1, 1.2, 0.8), seg=8)

def info(head, hr, neck, nr, body, br, top, **kw):
    d = dict(head=V(head), hr=hr, neck=neck, nr=nr, body=V(body), br=br, top=top, eth=False, neck_rot=(0, 0, 0), cloud=False)
    d.update(kw); return d

def critter(K, p, prim, belly, limb=None, hs=(1, 1, 0.95), big_feet=1.0):
    limb = limb or prim
    body = V(0, 0, Z0 + 0.28); head = V(0.02, 0, Z0 + 0.6)
    S(0.28, body, prim, p, (0.95, 1, 1.0))
    S(0.29, head, prim, p, hs)
    S(0.2, (0.18, 0, Z0 + 0.27), belly, p, (0.5, 0.9, 1.0))
    for s in (-1, 1):
        S(0.085 * big_feet, (0.1, s * 0.15, Z0 + 0.05), limb, p, (1.3, 1, 0.7))
        S(0.075, (0.04, s * 0.29, Z0 + 0.3), limb, p, (1, 0.8, 1.2))
    eyes(K, p, head, 0.29)
    return info(head, 0.29, Z0 + 0.45, 0.2, body, 0.28, Z0 + 0.9)

# ---------------- sub-types ----------------
def t_robot(c, p, K, v):
    body = V(0, 0, Z0 + 0.3); head = V(0.02, 0, Z0 + 0.66)
    box((0.42, 0.4, 0.36), body, K["prim"], p, bevel=0.07)
    box((0.56, 0.5, 0.38), head, K["metal"] if v else K["prim"], p, bevel=0.09)
    box((0.03, 0.42, 0.24), (0.3, 0, Z0 + 0.67), K["eye"], p, bevel=0.012)
    for s in (-1, 1):
        S(0.055, (0.315, s * 0.1, Z0 + 0.69), K["glow"], p, (0.4, 1, 1.25), seg=12)
        cyl(0.07, 0.07, (0.02, s * 0.3, Z0 + 0.66), K["metal"], p, verts=14, bevel=0.005, rot=(math.pi / 2, 0, 0))
        S(0.08, (0.02, s * 0.3, Z0 + 0.3), K["metal"], p, (1, 0.8, 1.4))
        box((0.17, 0.13, 0.1), (0.08, s * 0.12, Z0 + 0.05), K["sec"], p, bevel=0.03)
    box((0.03, 0.2, 0.05), (0.31, 0, Z0 + 0.58), K["glow"], p, bevel=0.01)
    box((0.02, 0.24, 0.17), (0.21, 0, Z0 + 0.32), K["sec"], p, bevel=0.015)
    rod(0.014, 0.2, (0.0, 0, Z0 + 0.85), (0.1 * (1 if v else 0), 0.1 * (1 if v else 0), 1), K["metal"], p)
    S(0.045, (0.0 + (0.02 if v else 0), 0.02 if v else 0, Z0 + 1.07), K["glow"], p)
    return info(head, 0.27, Z0 + 0.49, 0.26, body, 0.22, Z0 + 1.1)

def t_slime(c, p, K, v):
    G = c.m.glass(0.9)
    body = V(0, 0, Z0 + 0.3)
    S(0.4, body, G, p, (1, 1, 0.8))
    for i in range(7):
        a = i / 7 * TAU + 0.3
        S(0.085, (0.37 * math.cos(a), 0.37 * math.sin(a), Z0 + 0.04), G, p, (1, 1, 0.6))
    hc = V(0, 0, Z0 + 0.33)
    eyes(K, p, hc, 0.37, spread=0.42, up=0.05, size=0.2)
    n = 5
    cyl(0.14, 0.04, (0, 0, Z0 + 0.57), K["metal"], p, verts=20, bevel=0.005)
    for i in range(n):
        a = i / n * TAU
        spike(0.04, 0.12, (0.12 * math.cos(a), 0.12 * math.sin(a), Z0 + 0.57), (0, 0, 1), K["metal"], p)
        S(0.022, (0.12 * math.cos(a), 0.12 * math.sin(a), Z0 + 0.71), K["gem"], p, seg=6)
    gem_mesh(0.035, (0.14, 0, Z0 + 0.58), K["gem"], p)
    S(0.07, (-0.28, c.pick([-1, 1]) * 0.1, Z0 + 0.12), G, p)   # a tiny slime friend
    return info(hc, 0.37, Z0 + 0.43, 0.37, body, 0.38, Z0 + 0.74)

def t_fox(c, p, K, v):
    i = critter(K, p, K["prim"], K["cream"], K["sec"]); h = i["head"]
    side = c.pick([-1, 1]); big = c.uni(1.0, 1.25)
    for s in (-1, 1):
        spike(0.095 * big, 0.24 * big, h + V(-0.03, s * 0.16, 0.2), (-0.1, s * 0.35, 1), K["prim"], p)
        spike(0.055 * big, 0.15 * big, h + V(0.0, s * 0.16, 0.2), (-0.1, s * 0.35, 1), K["sec"], p)
        spike(0.05, 0.13, h + V(0.0, s * 0.25, -0.07), (-0.3, s, -0.25), K["cream"], p)
    S(0.1, h + V(0.24, 0, -0.08), K["cream"], p, (1.3, 1, 0.8))
    S(0.035, h + V(0.35, 0, -0.04), K["eye"], p, seg=8)
    pts = [V(-0.28, 0, Z0 + 0.14), V(-0.4, side * 0.08, Z0 + 0.22), V(-0.5, side * 0.14, Z0 + 0.36), V(-0.53, side * 0.12, Z0 + 0.52)]
    chain(p, pts, [0.08, 0.12, 0.14, 0.1], K["prim"])
    S(0.085, V(-0.54, side * 0.12, Z0 + 0.62), K["cream"], p)
    return i

def t_bear(c, p, K, v):
    i = critter(K, p, K["prim"], K["cream"]); h = i["head"]
    for s in (-1, 1):
        S(0.1, h + V(-0.03, s * 0.2, 0.2), K["prim"], p, (1, 1, 0.85))
        S(0.06, h + V(0.0, s * 0.2, 0.2), K["sec"], p, (0.6, 1, 0.9), seg=10)
    S(0.115, h + V(0.24, 0, -0.09), K["cream"], p, (1, 1.1, 0.85))
    nose(K, p, h, 0.29 * 1.25, -0.08)
    S(0.08, (-0.27, 0, Z0 + 0.2), K["prim"], p)
    if v: S(0.07, h + V(0.0, 0, 0.3), K["sec"], p)   # a tuft
    return i

def t_panda(c, p, K, v):
    W, B = K["white"], K["black"]
    body = V(0, 0, Z0 + 0.28); head = V(0.02, 0, Z0 + 0.6)
    S(0.28, body, W, p, (0.95, 1, 1)); S(0.29, head, W, p, (1, 1, 0.95))
    S(0.2, (0.18, 0, Z0 + 0.27), W, p, (0.5, 0.9, 1))
    for s in (-1, 1):
        S(0.085, (0.1, s * 0.15, Z0 + 0.05), B, p, (1.3, 1, 0.7))
        S(0.075, (0.04, s * 0.29, Z0 + 0.3), B, p, (1, 0.8, 1.2))
        S(0.1, head + V(-0.03, s * 0.21, 0.2), B, p, (1, 1, 0.85))
        d = V(1, s * 0.45, 0.12).normalized()
        S(0.075, head + d * 0.27, B, p, (0.4, 1, 1.4), rot=(0, 0, 0))
    S(0.2, (0.0, 0, Z0 + 0.4), B, p, (1.0, 1.35, 0.35))   # shoulder band
    eyes(K, p, head, 0.29, mat=B)
    S(0.1, head + V(0.24, 0, -0.09), W, p, (1, 1.1, 0.85)); nose(K, p, head, 0.29 * 1.2, -0.08, B)
    S(0.07, (-0.27, 0, Z0 + 0.2), W, p)
    return info(head, 0.29, Z0 + 0.45, 0.2, body, 0.28, Z0 + 0.9)

def t_bunny(c, p, K, v):
    i = critter(K, p, K["prim"], K["cream"], big_feet=1.3); h = i["head"]
    lop = (v == 1)
    for s in (-1, 1):
        d = V(-0.1, s * 0.9, 0.5) if lop else V(-0.1, s * 0.12, 1)
        b = h + V(-0.03, s * 0.1, 0.24)
        ell(b, d, 0.5, 0.075, K["prim"], p, 0.6)
        ell(b + V(0.03, 0, 0.02), d, 0.38, 0.045, K["skin"], p, 0.4)
    S(0.1, (-0.27, 0, Z0 + 0.2), K["cream"], p)
    S(0.03, h + V(0.28, 0, -0.04), K["skin"], p, seg=8)
    return i

def t_cat(c, p, K, v):
    i = critter(K, p, K["prim"], K["cream"]); h = i["head"]
    for s in (-1, 1):
        spike(0.1, 0.17, h + V(-0.02, s * 0.17, 0.2), (-0.05, s * 0.25, 1), K["prim"], p, verts=6)
        spike(0.055, 0.1, h + V(0.02, s * 0.17, 0.21), (-0.05, s * 0.25, 1), K["skin"], p, verts=6)
        for j in (-1, 0, 1):
            rod(0.005, 0.2, h + V(0.26, s * 0.1, -0.1 + j * 0.035), (0.6, s * 1.0, j * 0.35), K["white"], p)
    for j in (-1, 0, 1):   # stripes
        S(0.035, h + V(0.0 + 0.0, j * 0.07, 0.285), K["sec"], p, (0.6, 0.35, 1.1), rot=(0, 0, 0), seg=8)
        S(0.045, i["body"] + V(-0.22, j * 0.12, 0.12 + 0.02 * j), K["sec"], p, (0.5, 1, 0.5), seg=8)
    nose(K, p, h, 0.29, -0.16, K["skin"])
    side = c.pick([-1, 1]); pts = []
    for k in range(8):
        t = k / 7
        pts.append(V(-0.28 - 0.17 * math.sin(t * math.pi * 0.9), side * 0.1 * math.sin(t * TAU), Z0 + 0.1 + 0.62 * t))
    chain(p, pts, [0.07] * 6 + [0.065, 0.06], K["prim"])
    S(0.06, pts[-1] + V(0, 0, 0.03), K["sec"], p)
    return i

def t_owl(c, p, K, v):
    body = V(0, 0, Z0 + 0.38); head = V(0.04, 0, Z0 + 0.62)
    S(0.34, body, K["prim"], p, (0.9, 0.95, 1.12))
    S(0.26, (0.15, 0, Z0 + 0.32), K["cream"], p, (0.5, 0.9, 1.05))
    for j in range(3):
        for s in (-1, 1): S(0.04, (0.27 - j * 0.01, s * 0.07 * (1 + j * 0.2) , Z0 + 0.4 - j * 0.1), K["sec"], p, (0.4, 1, 0.8), seg=8)
    for s in (-1, 1):
        S(0.135, (0.2, s * 0.15, Z0 + 0.6), K["white"], p, (0.4, 1, 1), seg=14)
        S(0.07, (0.25, s * 0.15, Z0 + 0.6), K["eye"], p, (0.4, 1, 1.1), seg=10)
        S(0.025, (0.28, s * 0.14, Z0 + 0.64), K["white"], p, seg=6)
        S(0.1, (0.2, s * 0.19, Z0 + 0.52), K["blush"], p, (0.2, 1, 0.5), seg=8)
        spike(0.07, 0.18 + 0.05 * v, (0.0, s * 0.2, Z0 + 0.76), (-0.1, s * 0.4, 1), K["prim"], p)
        ell((0.0, s * 0.3, Z0 + 0.55), (0.1, s * 0.5, -1), 0.3, 0.09, K["sec"], p, 0.4)
        S(0.06, (0.1, s * 0.1, Z0 + 0.03), K["skin"], p, (1.5, 1, 0.4))
    spike(0.05, 0.11, (0.22, 0, Z0 + 0.55), (1, 0, -0.3), K["skin"], p, verts=8)
    ell((-0.25, 0, Z0 + 0.3), (-1, 0, -0.35), 0.22, 0.08, K["sec"], p, 0.4)
    return info(head, 0.3, Z0 + 0.55, 0.3, body, 0.3, Z0 + 0.88)

def t_dragon(c, p, K, v):
    i = critter(K, p, K["prim"], K["cream"], K["prim"]); h = i["head"]; b = i["body"]
    for s in (-1, 1):
        if v: ell(h + V(-0.04, s * 0.14, 0.2), (-0.7, s * 0.9, 0.9), 0.26, 0.05, K["cream"], p)
        else: spike(0.05, 0.2, h + V(-0.05, s * 0.14, 0.22), (-0.5, s * 0.3, 1), K["cream"], p)
        ell(b + V(-0.1, s * 0.1, 0.14), (-0.3, s * 1, 0.7), 0.32, 0.1, K["sec"], p, 0.25)
        ell(b + V(-0.1, s * 0.12, 0.2), (-0.3, s * 0.9, 0.9), 0.22, 0.07, K["skin"], p, 0.25)
    S(0.1, h + V(0.22, 0, -0.08), K["prim"], p, (1.2, 1.1, 0.8))
    for s in (-1, 1): S(0.015, h + V(0.31, s * 0.05, -0.02), K["eye"], p, seg=6)
    for k, a in enumerate((0.3, 0.7, 1.1, 1.5)):
        d = V(-math.sin(a), 0, math.cos(a)); spike(0.04, 0.1, b + d * 0.26, d, K["sec"], p, verts=8)
    side = c.pick([-1, 1])
    pts = [V(-0.28 - 0.1 * k, side * 0.05 * k * k * 0.5, Z0 + 0.12 - 0.012 * k + (0.03 * k if k > 3 else 0)) for k in range(5)]
    chain(p, pts, [0.1, 0.085, 0.07, 0.055, 0.045], K["prim"])
    spike(0.06, 0.14, pts[-1], (-1, side * 0.4, 0.4), K["sec"], p, verts=6)
    return i

def t_penguin(c, p, K, v):
    body = V(0, 0, Z0 + 0.32); head = V(0.02, 0, Z0 + 0.66)
    S(0.3, body, K["sec"], p, (0.95, 1, 1.1)); S(0.27, head, K["sec"], p)
    S(0.25, (0.12, 0, Z0 + 0.3), K["cream"], p, (0.55, 0.85, 1.05))
    S(0.19, (0.1, 0, Z0 + 0.66), K["cream"], p, (0.55, 1.15, 0.85))
    eyes(K, p, head, 0.27, spread=0.5, up=0.1, size=0.22)
    spike(0.05, 0.12, (0.26, 0, Z0 + 0.6), (1, 0, -0.1), K["skin"], p, verts=8)
    for s in (-1, 1):
        ell((0.0, s * 0.28, Z0 + 0.5), (0.1, s * 0.5, -1), 0.34, 0.07, K["sec"], p, 0.35)
        S(0.09, (0.1, s * 0.12, Z0 + 0.03), K["skin"], p, (1.5, 1, 0.35))
    if v: S(0.06, head + V(0, 0, 0.28), K["prim"], p)
    else: spike(0.03, 0.12, head + V(0, 0, 0.24), (-0.3, 0, 1), K["sec"], p, verts=6)
    return info(head, 0.27, Z0 + 0.5, 0.26, body, 0.3, Z0 + 0.95)

def t_ghost(c, p, K, v):
    G = c.m.glass(0.88); hc = V(0, 0, Z0 + 0.58)
    S(0.3, hc, G, p, (1, 1, 1.05))
    cyl(0.04, 0.4, (0, 0, Z0 + 0.34), G, p, verts=20, r2=0.29, bevel=0)
    pts = [V(-0.05 - 0.07 * k, 0.07 * math.sin(k * 0.9) * (1 if v == 0 else -1), Z0 + 0.14 + 0.03 * k * k * 0.3) for k in range(7)]
    chain(p, pts, [0.1, 0.09, 0.08, 0.07, 0.055, 0.045, 0.035], G)
    for s in (-1, 1): S(0.07, (0.05, s * 0.3, Z0 + 0.5), G, p, (1, 1.4, 0.8))
    eyes(K, p, hc, 0.3, spread=0.42, up=0.1, size=0.22)
    return info(hc, 0.3, Z0 + 0.38, 0.27, hc, 0.3, Z0 + 0.9, eth=True, cloud=True)

def t_fire(c, p, K, v):
    F = c.m.custom("Fire", c.pal["primary"], 0.0, 0.5, emit=c.pal["primary"], strength=0.7)
    hc = V(0, 0, Z0 + 0.36)
    S(0.3, hc, F, p, (1, 1, 1.0))
    for s in (-1, 1):
        S(0.08, (0.04, s * 0.32, Z0 + 0.3), K["glow"], p, (1, 0.8, 1.2))
        S(0.08, (0.08, s * 0.14, Z0 + 0.05), K["glow"], p, (1.3, 1, 0.7))
    n = 6 + v
    for k in range(n):
        a = k / n * TAU + c.uni(-0.2, 0.2); L = c.uni(0.22, 0.38)
        spike(0.1, L, (0.12 * math.cos(a), 0.12 * math.sin(a), Z0 + 0.58), (0.35 * math.cos(a), 0.35 * math.sin(a), 1), K["glow"], p)
    spike(0.13, 0.44, (0, 0, Z0 + 0.58), (-0.1, 0, 1), K["glow"], p)
    spike(0.07, 0.22, (-0.05, 0, Z0 + 0.58), (-0.1, 0, 1), K["white"], p)
    spike(0.08, 0.3, (-0.22, 0, Z0 + 0.3), (-1, 0, 0.7), K["glow"], p)
    eyes(K, p, hc, 0.3, spread=0.42, up=0.1, size=0.22)
    return info(hc, 0.3, Z0 + 0.5, 0.26, hc, 0.3, Z0 + 1.0, eth=True)

def t_water(c, p, K, v):
    W = c.m.glass(0.78); hc = V(0, 0, Z0 + 0.33)
    S(0.33, hc, W, p, (1, 1, 0.95))
    cyl(0.2, 0.42, (0, 0, Z0 + 0.66), W, p, verts=20, r2=0.0, bevel=0)
    torus(0.38, 0.025, (0, 0, Z0 + 0.03), W, p)
    for s in (-1, 1):
        S(0.08, (0.04, s * 0.34, Z0 + 0.28), W, p, (1, 0.8, 1.2))
        S(0.07 + 0.02 * v, (0.0, s * 0.45, Z0 + 0.6 + 0.12 * s * s), W, p)
    S(0.05, (0.3, 0.1, Z0 + 0.8), W, p)
    eyes(K, p, hc, 0.31, spread=0.42, up=0.08, size=0.22)
    return info(hc, 0.31, Z0 + 0.5, 0.27, hc, 0.31, Z0 + 0.88, eth=True)

def t_golem(c, p, K, v):
    R = K["stone2"]; body = V(0, 0, Z0 + 0.3); head = V(0.02, 0, Z0 + 0.67)
    box((0.5, 0.46, 0.44), body, R, p, bevel=0.07)
    box((0.4, 0.4, 0.3), head, R, p, bevel=0.07)
    for s in (-1, 1):
        S(0.07, (0.2, s * 0.1, Z0 + 0.69), K["glow"], p, (0.4, 1, 1.2), seg=10)
        box((0.17, 0.17, 0.2), (0.02, s * 0.37, Z0 + 0.26), R, p, bevel=0.05)
        box((0.16, 0.14, 0.12), (0.08, s * 0.13, Z0 + 0.06), R, p, bevel=0.04)
        S(0.06, (-0.12, s * 0.15, Z0 + 0.58 + v * 0.03), K["prim"], p, (1, 1, 0.5))
    rune(c.seed + 3, 0.09, (0.255, 0, Z0 + 0.32), K["glow"], p, rot=(math.pi / 2, 0, math.pi / 2))
    for k in range(4):
        S(0.07 + 0.02 * (k % 2), (c.uni(-0.12, 0.1), c.uni(-0.15, 0.15), Z0 + 0.82 + 0.02 * k), K["prim"], p, (1, 1, 0.7))
    for k in range(3):
        gem_mesh(0.07, (-0.26, (k - 1) * 0.14, Z0 + 0.4 + 0.05 * (k % 2)), K["gem"], p, rot=(0, -0.5, 0))
    return info(head, 0.22, Z0 + 0.5, 0.27, body, 0.25, Z0 + 0.92)

def t_wind(c, p, K, v):
    W = K["white"]; hc = V(0, 0, Z0 + 0.6)
    S(0.3, hc, W, p)
    for s in (-1, 1): S(0.17, (-0.02, s * 0.27, Z0 + 0.55), W, p)
    S(0.18, (-0.12, 0, Z0 + 0.84), W, p); S(0.14, (-0.22, 0.12 * (1 if v else -1), Z0 + 0.62), W, p)
    sw = c.m.glass(0.6)
    for k in range(5):
        torus(0.27 - 0.04 * k, 0.03, (0.02 * k * (1 if k % 2 else -1), 0, Z0 + 0.36 - 0.07 * k), sw, p, rot=(0.12 * (1 if k % 2 else -1), 0, 0), seg=24, minor=8)
    for s in (-1, 1): S(0.07, (0.02, s * 0.42, Z0 + 0.5), W, p)
    eyes(K, p, hc, 0.3, spread=0.42, up=0.08, size=0.22)
    return info(hc, 0.3, Z0 + 0.4, 0.3, hc, 0.3, Z0 + 0.95, eth=True, cloud=True)

def t_mushroom(c, p, K, v):
    hc = V(0, 0, Z0 + 0.32); capc = V(0, 0, Z0 + 0.66)
    S(0.2, hc, K["cream"], p, (1, 1, 1.35))
    S(0.44, capc, K["prim"], p, (1, 1, 0.62))
    S(0.38, (0, 0, Z0 + 0.52), K["sec"], p, (1, 1, 0.22))
    for k in range(7 + v * 2):
        th = c.uni(0, TAU); ph = c.uni(0.15, 1.0)
        pos = capc + V(0.44 * math.sin(ph) * math.cos(th), 0.44 * math.sin(ph) * math.sin(th), 0.27 * math.cos(ph)) * 1.01
        S(0.055 + 0.015 * (k % 3), pos, K["cream"], p, (1, 1, 0.45), seg=8)
    for s in (-1, 1):
        S(0.065, (0.03, s * 0.2, Z0 + 0.24), K["cream"], p, (1, 0.8, 1.2))
        S(0.08, (0.06, s * 0.1, Z0 + 0.04), K["cream"], p, (1.3, 1, 0.7))
    eyes(K, p, hc + V(0, 0, 0.0), 0.21, spread=0.45, up=0.15, size=0.22)
    return info(hc, 0.21, Z0 + 0.5, 0.25, hc, 0.2, Z0 + 0.95)

def t_jelly(c, p, K, v):
    G = c.m.glass(0.8); hc = V(0, 0, Z0 + 0.62)
    S(0.36, hc, G, p, (1, 1, 0.85))
    torus(0.33, 0.045, (0, 0, Z0 + 0.5), K["sec"], p, seg=24, minor=8)
    for k in range(3): S(0.04, (0.0 + 0.1 * (k - 1), 0.15 * (k - 1), Z0 + 0.88), K["sec"], p, (1, 1, 0.5), seg=8)
    n = 8
    for k in range(n):
        a = k / n * TAU + 0.2; pts = []
        for j in range(5):
            r = 0.26 + 0.03 * math.sin(j * 1.5 + k)
            pts.append(V(r * math.cos(a) + 0.03 * math.sin(j + k), r * math.sin(a), Z0 + 0.44 - 0.085 * j))
        chain(p, pts, [0.04, 0.036, 0.032, 0.028, 0.024], G)
    for s in (-1, 1):
        chain(p, [V(0.08, s * 0.08, Z0 + 0.46 - 0.1 * j) for j in range(4)], [0.05, 0.045, 0.04, 0.035], K["sec"])
    eyes(K, p, hc, 0.34, spread=0.42, up=0.05, size=0.2)
    return info(hc, 0.34, Z0 + 0.5, 0.33, hc, 0.33, Z0 + 0.98, eth=True, cloud=True)

def t_axolotl(c, p, K, v):
    body = V(-0.02, 0, Z0 + 0.25); head = V(0.2, 0, Z0 + 0.34)
    S(0.28, body, K["prim"], p, (1.35, 0.85, 0.8))
    S(0.3, head, K["prim"], p, (1.0, 1.15, 0.85))
    S(0.2, (0.04, 0, Z0 + 0.17), K["cream"], p, (1.3, 0.8, 0.6))
    for s in (-1, 1):
        for j in range(3):
            b = head + V(-0.05, s * 0.28, 0.0 + 0.07 * j)
            ell(b, (-0.4 - 0.1 * j, s * 1, 0.35 + 0.35 * j), 0.22, 0.025, K["cloth"], p)
            S(0.035, b + V(-0.4, s * 1, 0.35 + 0.35 * j).normalized() * 0.22, K["cloth"], p, seg=8)
        S(0.07, (0.18, s * 0.22, Z0 + 0.05), K["prim"], p, (1.4, 1, 0.6)); S(0.07, (-0.2, s * 0.2, Z0 + 0.05), K["prim"], p, (1.4, 1, 0.6))
    pts = [V(-0.3 - 0.11 * k, 0.04 * math.sin(k * 1.2), Z0 + 0.22 - 0.01 * k) for k in range(5)]
    chain(p, pts, [0.16, 0.14, 0.12, 0.09, 0.06], K["prim"]); [None]
    eyes(K, p, head, 0.3, spread=0.62, up=0.28, size=0.15)
    return info(head, 0.3, Z0 + 0.33, 0.27, body + V(0.1, 0, 0), 0.26, Z0 + 0.72, neck_rot=(0, math.pi / 2, 0), neck_x=0.05)

TYPES = [t_robot, t_slime, t_fox, t_bear, t_bunny, t_owl, t_dragon, t_penguin, t_ghost, t_fire, t_water, t_golem, t_wind, t_cat,
         t_mushroom, t_jelly, t_axolotl, t_panda]

# ---------------- build ----------------
def build(c):
    root = c.root("spirit"); root.rotation_euler = (0, 0, math.radians(15))
    t1, t2, t3, t4, t5 = [c.tier(i) for i in range(1, 6)]
    m = c.m
    K = dict(prim=m.primary(), sec=m.secondary(), cloth=m.cloth(), skin=m.skin(), metal=m.metal(), gem=m.gem(), glow=m.glow(1.6),
             stone=m.stone(), stone2=m.stone2(),
             cream=m.custom("Cream", (0.97, 0.93, 0.84), 0, 0.7), white=m.custom("White", (1, 1, 1), 0, 0.5),
             eye=m.custom("Eye", (0.02, 0.02, 0.04), 0, 0.15), blush=m.custom("Blush", (1.0, 0.55, 0.55), 0, 0.8),
             black=m.custom("Black", (0.04, 0.04, 0.06), 0, 0.6))
    k = c.seed % 18; v = c.seed // 18
    # plinth (tier 1)
    cyl(0.46, 0.06, (0, 0, 0.03), K["stone"], t1, verts=28, bevel=0.01)
    cyl(0.4, 0.04, (0, 0, 0.08), K["stone2"], t1, verts=28, bevel=0.01)
    I = info((0, 0, 0), 0.3, 0.5, 0.25, (0, 0, 0.4), 0.28, 1.0)
    I = TYPES[k](c, t1, K, v)
    if I["cloud"]:
        for j in range(7):
            a = j / 7 * TAU
            S(0.13, (0.38 * math.cos(a), 0.38 * math.sin(a), 0.1), K["white"], t1, (1, 1, 0.6), seg=12)
    h, hr, nz, nr, b, br = I["head"], I["hr"], I["neck"], I["nr"], I["body"], I["br"]
    zc = b.z + 0.1
    # ---- tier 2: scarf, backpack / bow, flower
    if "neck_x" in I:
        sc_loc = V(I["neck_x"], 0, nz - 0.05)
    else:
        sc_loc = V(0, 0, nz)
    torus(nr + 0.02, 0.05, sc_loc, K["cloth"], t2, rot=I["neck_rot"], seg=28, minor=10)
    sx = sc_loc + V(nr * 0.75, 0, 0) if "neck_x" not in I else sc_loc + V(0.1, 0.18, 0)
    S(0.07, sx + V(0.0, nr * 0.55, 0), K["cloth"], t2)
    ell(sx + V(0.0, nr * 0.5, -0.02), (0.3, 0.2, -1), 0.3 if k != 13 else 0.42, 0.065, K["cloth"], t2, 0.3)
    ell(sx + V(0.02, nr * 0.62, -0.03), (0.0, 0.5, -1), 0.2, 0.06, K["sec"], t2, 0.3)
    if I["eth"]:
        for s in (-1, 1):
            spike(0.07, 0.12, h + V(-0.02, s * 0.1, hr + 0.01 + 0.06), (0, s * 1.0, 0.15), K["cloth"], t2, verts=6)
        S(0.04, h + V(-0.02, 0, hr + 0.08), K["cloth"], t2, seg=8)
    else:
        bp = V(-(br + 0.05), 0, b.z + 0.03)
        box((0.14, 0.24, 0.26), bp, K["cloth"], t2, bevel=0.05)
        box((0.04, 0.14, 0.08), bp + V(-0.07, 0, 0.0), K["metal"], t2, bevel=0.01)
        for s in (-1, 1): torus(0.12, 0.012, b + V(0.0, s * 0.16, 0.12), K["sec"], t2, rot=(0, 0, 0), seg=16, minor=6) if False else None
    side = -1 if c.chance(0.5) else 1
    fp = h + V(0.12, side * hr * 0.75, hr * 0.62) if not I["eth"] else h + V(0.12, side * hr * 0.7, hr * 0.7)
    for j in range(5):
        a = j / 5 * TAU
        S(0.032, fp + V(0, 0.045 * math.cos(a), 0.045 * math.sin(a)), K["cloth"], t2, seg=8)
    S(0.03, fp, K["gem"], t2, seg=8)
    # ---- tier 3: armour and glowing markings
    for s in (-1, 1):
        S(0.11, b + V(0, s * (br + 0.02), nz - b.z - 0.04), K["metal"], t3, (1.0, 0.7, 0.5))
        gem_mesh(0.03, b + V(0.02, s * (br + 0.1), nz - b.z), K["gem"], t3)
    fwd = b + V(br * 0.95 + 0.03, 0, 0.08)
    torus(0.07, 0.014, fwd, K["metal"], t3, rot=(0, math.pi / 2, 0), seg=20, minor=8)
    gem_mesh(0.05, fwd + V(0.01, 0, 0), K["glow"], t3, rot=(0, 0, 0))
    gem_mesh(0.035, h + V(hr * 0.86, 0, hr * 0.5), K["glow"], t3, rot=(0, math.pi * 0.2, 0))
    rune_ring(0.355, 10, 0.05, 0.16, K["glow"], t3)
    for s in (-1, 1):   # glowing cheek/arm marks
        S(0.03, b + V(0.12, s * (br + 0.0), 0.0), K["glow"], t3, (0.5, 1, 1), seg=8)
    # ---- tier 4: orbiting rings and gems, aura
    for ri, (R, tilt) in enumerate(((0.52, 1.0), (0.6, -0.8))):
        torus(R, 0.016, (0, 0, zc), K["glow"], t4, rot=(tilt, 0, ri * 0.8), seg=64, minor=8)
        for q in range(4):
            a = q / 4 * TAU + ri * 0.7
            pos = V(R * math.cos(a), R * math.sin(a) * math.cos(tilt), R * math.sin(a) * math.sin(tilt))
            pos = V(pos.x * math.cos(ri * 0.8) - pos.y * math.sin(ri * 0.8), pos.x * math.sin(ri * 0.8) + pos.y * math.cos(ri * 0.8), pos.z)
            gem_mesh(0.05, pos + V(0, 0, zc), K["gem"] if (q + ri) % 2 else K["metal"], t4, stretch=1.5)
    S(0.52, (0, 0, zc), m.glass(0.035), t4, (1, 1, 1.1), seg=24)
    torus(0.43, 0.022, (0, 0, 0.1), K["glow"], t4, seg=40, minor=8)
    # ---- tier 5: LEGENDARY wings, halo, sparks
    G = m.glass(0.55); G2 = m.gem(0.9, 0.5)
    root_y = br * 0.35
    for s in (-1, 1):
        wr = V(-br * 0.8, s * root_y, zc + 0.12)
        for j, (ang, L) in enumerate(((20, 0.42), (45, 0.56), (70, 0.62), (95, 0.54), (120, 0.4))):
            a = math.radians(ang)
            d = V(-0.55, s * math.sin(a), math.cos(a) * 0.9 + 0.1)
            ell(wr, d, L, 0.075, G, t5, 0.3)
            ell(wr, d, L * 0.62, 0.045, G2, t5, 0.3)
    torus(0.2, 0.022, h + V(-0.03, 0, hr + 0.17), K["glow"], t5, rot=(0.12, 0.05, 0), seg=32, minor=8)
    torus(0.52, 0.03, (0, 0, 0.07), K["metal"], t5, seg=48, minor=10)
    for q in range(5):
        a = q / 5 * TAU
        spike(0.025, 0.07, h + V(-0.03 + 0.2 * math.cos(a), 0.2 * math.sin(a) * 1.0, hr + 0.28), (math.cos(a) * 0.2, math.sin(a) * 0.2, 1), K["gem"], t5, verts=6) if False else None
    gem_mesh(0.05, h + V(-0.03, 0, hr + 0.4), K["glow"], t5, stretch=1.8)
    for q in range(16):
        a = c.uni(0, TAU); r = c.uni(0.45, 0.85)
        gem_mesh(c.uni(0.018, 0.035), V(r * math.cos(a), r * math.sin(a), c.uni(0.15, 1.25)), K["glow"], t5, stretch=2.2, rot=(c.uni(0, 3), c.uni(0, 3), 0))

looks.run("spirits", "avatar", build, ["Sprite", "Robo", "Slime", "Cub", "Elemental", "Wisp", "Critter", "Familiar"],
          default_seeds=range(0, 30), tags=("avatar", "creature"))
