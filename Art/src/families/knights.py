"""Knights: armoured, friendly collectible-toy heroes. 10 sub-types x 3 variants (seed%10 = sub-type, seed//10 = variant).
Figure faces +X (the framework camera looks from about 35 degrees off +X). Original procedural art, CC0."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from looks import *
import looks

PI = math.pi
NOUNS = ["Knight", "Paladin", "Samurai", "Viking", "Gladiator", "Sentinel", "Champion", "Warden"]

def S(r, loc, mat, par, sc=(1, 1, 1), seg=14): return sphere(r, loc, mat, par, scale=sc, seg=seg)
def B(size, loc, mat, par, rot=(0, 0, 0), bevel=0.008): return box(size, loc, mat, par, bevel=bevel, rot=rot)
def Cy(r, h, loc, mat, par, verts=12, r2=None, rot=(0, 0, 0)): return cyl(r, h, loc, mat, par, verts=verts, bevel=0, rot=rot, r2=r2)
def Co(r, h, loc, mat, par, verts=10, rot=(0, 0, 0)): return cone(r, h, loc, mat, par, verts=verts, rot=rot)

def dome(r, loc, mat, par, cut=0.0, sc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=18, ring_count=9, location=loc)
    o = bpy.context.object; o.scale = sc
    bpy.ops.object.transform_apply(scale=True)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < cut * r], context='VERTS')
    bm.to_mesh(o.data); bm.free()
    return M._finish(o, mat, par, True, 0)

def build(c):
    r = c.root("knight")
    r.rotation_euler = (0, 0, 0.3)
    T1, T2, T3, T4, T5 = [c.tier(i) for i in range(1, 6)]
    m = c.m
    gold = c.m.custom("Gold", (1.0, 0.72, 0.26), 0.7, 0.32)
    dark = c.m.custom("Dark", (0.05, 0.05, 0.07), 0.0, 0.5)
    k, v = c.seed % 10, c.seed // 10
    rn = c.rng
    # ---- proportions ----
    base = 0.08
    lh, th, R, bw = 0.26, 0.30, 0.19, 0.36
    if k == 6: lh, th, R, bw = 0.13, 0.30, 0.22, 0.46
    if k == 8: th, bw = 0.32, 0.40
    if k == 1: bw = 0.40
    R *= c.uni(0.97, 1.05)
    top = base + lh + th
    hz = top + R * 0.75
    ay = bw / 2 + 0.06
    hand_z = top - 0.30
    metal, prim, sec, cloth, skin = m.custom("Armor", tuple(min(1.0, x * 1.05) for x in c.pal["metal"]), 0.55, 0.38), m.primary(), m.secondary(), m.cloth(), m.skin()

    # ---- plinth ----
    cyl(0.44, base, (0, 0, base / 2), m.stone(), T1, verts=c.pick([8, 12, 24]), bevel=0.01)
    cyl(0.38, 0.025, (0, 0, base + 0.01), m.stone2(), T1, verts=24, bevel=0)

    # ---- legs / boots ----
    wide = k in (2, 7)
    for s in (-1, 1):
        if wide: Cy(0.12, lh + 0.02, (0, s * 0.1, base + lh / 2), cloth if k == 7 else prim, T1, 14, r2=0.085)
        else: Cy(0.08, lh + 0.02, (0, s * 0.1, base + lh / 2), metal, T1, 12)
        B((0.24, 0.13, 0.07), (0.05, s * 0.1, base + 0.045), sec, T1, bevel=0.02)
    # ---- torso ----
    B((0.28, bw, th), (0, 0, base + lh + th / 2), metal, T1, bevel=0.05)
    B((0.03, bw * 0.55, th * 0.9), (0.15, 0, base + lh + th / 2 - 0.01), prim, T1, bevel=0.01)
    S(0.1, (0.17, 0, top - 0.09), gold if False else metal, T1, (0.3, 1.2, 0.8))
    # ---- head ----
    S(R, (0, 0, hz), skin, T1, seg=18)
    closed = k in (0, 1, 8, 9)
    def eyes():
        for s in (-1, 1): S(0.024, (R * 0.9, s * R * 0.36, hz + 0.02), dark, T1, seg=8)
        S(0.022, (R * 0.98, 0, hz - 0.02), skin, T1, (1, 1, 1), seg=8)
    if not closed: eyes()
    # ---- helm + signature per sub-type ----
    if k == 0:
        S(R * 1.1, (0, 0, hz + 0.01), metal, T1, seg=18)
        B((0.03, R * 1.3, 0.05), (R * 1.0, 0, hz + 0.02), dark, T1, bevel=0.01)
        if v == 1: B((0.03, 0.05, R * 1.0), (R * 1.0, 0, hz - 0.03), dark, T1, bevel=0.01)
        if v == 2:
            for yy in (-0.07, 0, 0.07): B((0.03, 0.015, 0.1), (R * 1.0, yy, hz - 0.04), dark, T1, bevel=0.003)
        for s in (-1, 1): S(0.02, (R * 0.92, s * R * 0.35, hz + 0.02), m.glow(1.0), T1, seg=6)
        if v == 0:
            for i in range(8):
                a = i / 7
                S(0.05 * (1.05 - 0.3 * a), (-0.02 - 0.17 * a, 0, hz + R * 1.0 + 0.10 * math.sin(a * 2.6)), prim, T1, (1.2, 0.8, 1))
        elif v == 1:
            for i in range(5):
                a = (i - 2) * 0.35
                B((0.02, 0.04, 0.2), (-0.02, math.sin(a) * 0.12, hz + R * 1.1 + 0.07), prim, T1, rot=(-a, 0, 0), bevel=0.004)
        else:
            for i in range(5): Co(0.04, 0.12, (0.05 - 0.06 * i, 0, hz + R * 1.05 + 0.03), prim, T1, 6)
    elif k == 1:
        S(R * 1.1, (0, 0, hz + 0.01), metal, T1, seg=18)
        B((0.03, R * 1.3, 0.05), (R * 1.0, 0, hz + 0.02), dark, T1, bevel=0.01)
        B((0.03, 0.05, R * 0.9), (R * 1.0, 0, hz - 0.03), dark, T1, bevel=0.01)
        for s in (-1, 1):
            S(0.02, (R * 0.92, s * R * 0.32, hz + 0.02), m.glow(1.0), T1, seg=6)
            for j in range(3):
                B((0.015, 0.14 - 0.03 * j, 0.035), (-0.02, s * (R * 1.1 + 0.07 + 0.015 * j), hz + 0.05 + 0.035 * j), gold, T1, rot=(s * -0.5, 0, 0), bevel=0.004)
        if v == 1:
            for i in range(6): S(0.045, (-0.02 - 0.05 * i, 0, hz + R * 1.0 + 0.05 + 0.02 * i), sec, T1, seg=8)
        elif v == 2:
            B((0.04, 0.03, 0.2), (0.0, 0, hz + R + 0.1), gold, T1); B((0.04, 0.12, 0.03), (0.0, 0, hz + R + 0.13), gold, T1)
        else:
            Co(0.06, 0.18, (0, 0, hz + R + 0.1), gold, T1, 8)
    elif k == 2:
        dome(R * 1.1, (0, 0, hz + 0.01), metal, T1, cut=0.2)
        Cy(R * 1.55, 0.03, (-0.01, 0, hz + R * 0.22), metal, T1, 18, r2=R * 1.1)
        Cy(R * 1.45, 0.07, (-0.03, 0, hz - R * 0.45), prim, T1, 18, r2=R * 1.0)
        for s in (-1, 1):
            B((0.02, 0.012, 0.22 + 0.05 * v), (R * 1.1, s * 0.08, hz + R * 1.0 + 0.1), gold, T1, rot=(s * 0.45, 0, 0), bevel=0.003)
        if v == 1: S(0.05, (R * 1.12, 0, hz + R * 0.8), m.gem(), T1, seg=8)
        if v == 2:
            for s in (-1, 1): B((0.1, 0.02, 0.03), (-0.02, s * 0.2, hz + 0.08), sec, T1)
        for s in (-1, 1): Cy(0.012, 0.1, (R * 0.7, s * 0.07, hz - R * 0.35), dark, T1, 6, rot=(PI / 2, 0, 0)) if False else None
    elif k == 3:
        dome(R * 1.1, (0, 0, hz + 0.01), metal, T1, cut=0.15)
        Cy(R * 1.12, 0.04, (0, 0, hz + R * 0.2), gold if False else sec, T1, 16)
        B((0.025, 0.05, R * 0.9), (R * 1.0, 0, hz + 0.02), metal, T1, bevel=0.005)
        if v != 1:
            for s in (-1, 1):
                for j in range(5):
                    S(0.045 * (1 - j * 0.15), (0, s * (R * 1.0 + 0.045 * j + 0.004 * j * j * 2), hz + 0.07 + 0.045 * j + 0.012 * j * j), prim if False else cloth, T1, seg=8)
        else:
            for s in (-1, 1):
                for j in range(3):
                    B((0.015, 0.1 - 0.015 * j, 0.06), (-0.02 - 0.03 * j, s * (R * 1.0 + 0.04 + 0.05 * j), hz + 0.12 + 0.09 * j), metal, T1, rot=(s * -0.8, 0, 0), bevel=0.003)
        Co(R * 0.8, 0.28, (R * 0.4, 0, hz - R * 0.9), prim if v == 2 else sec, T1, 10, rot=(PI, 0, 0))
        for s in (-1, 1): S(0.04, (R * 0.55, s * R * 0.2, hz - R * 0.45), sec, T1, seg=8)
    elif k == 4:
        dome(R * 1.1, (0, 0, hz + 0.01), metal, T1, cut=0.1)
        for s in (-1, 1): B((0.1, 0.03, 0.17), (0.03, s * R * 1.0, hz - 0.03), metal, T1, bevel=0.008)
        B((0.34, 0.045, 0.1), (-0.01, 0, hz + R * 1.0 + 0.0), prim if v != 1 else sec, T1, bevel=0.015)
        if v == 0:
            for i in range(7): S(0.03, (-0.15 + 0.05 * i, 0, hz + R + 0.07 + 0.03 * math.sin(i / 6 * PI)), prim, T1, seg=8)
        elif v == 1:
            B((0.5, 0.03, 0.04), (0, 0, hz + R + 0.07), prim, T1, bevel=0.01)
        else:
            for i in range(6): Co(0.035, 0.12, (-0.1 + 0.05 * i, 0, hz + R + 0.1), prim, T1, 5)
        for s in (-1, 1): Cy(0.03, 0.02, (R * 0.2, s * R * 0.2, hz + R * 0.95), gold if False else metal, T1, 8)
    elif k == 5:
        dome(R * 1.08, (0, 0, hz + 0.02), metal, T1, cut=0.1)
        Cy(R * 1.7, 0.03, (0, 0, hz + R * 0.1), metal, T1, 20, r2=R * 1.15)
        Co(0.04, 0.09, (0, 0, hz + R * 1.1 + 0.03), metal, T1, 8)
        if v == 1: B((0.03, 0.04, 0.12), (R * 1.0, 0, hz - 0.04), metal, T1, bevel=0.006)
        if v == 2:
            for yy in (-0.07, 0.07): S(0.035, (R * 0.0, yy, hz + R * 1.35), prim, T1, seg=8)
        B((0.02, R * 1.8, 0.05), (R * 1.35, 0, hz + 0.0), prim if v else sec, T1, bevel=0.005) if v == 2 else None
    elif k == 6:
        dome(R * 1.1, (0, 0, hz + 0.01), metal, T1, cut=0.2)
        Cy(R * 1.12, 0.04, (0, 0, hz + R * 0.35), sec, T1, 16)
        for i in range(8): S(0.016, (math.cos(i * 0.785) * R * 1.12, math.sin(i * 0.785) * R * 1.12, hz + R * 0.35), gold if False else metal, T1, seg=6)
        B((0.025, 0.05, R * 0.9), (R * 1.0, 0, hz + 0.02), metal, T1, bevel=0.005)
        Co(R * 0.95, 0.32, (R * 0.4, 0, hz - R * 0.9), cloth, T1, 14, rot=(PI, 0, 0))
        S(R * 0.55, (R * 0.55, 0, hz - R * 0.5), cloth, T1, (0.8, 1.4, 0.9))
        for s in (-1, 1):
            S(0.05, (R * 0.6, s * R * 0.5, hz - R * 0.85), cloth, T1, seg=8)
            S(0.04, (R * 0.6, s * R * 0.55, hz - R * 1.2), prim, T1, seg=8)
        if v == 1:
            for s in (-1, 1): Co(0.045, 0.2, (0, s * R * 1.0, hz + R * 0.6), metal, T1, 8, rot=(s * -0.9, 0, 0))
        if v == 2: B((0.04, 0.03, 0.12), (0.0, 0, hz + R * 1.05 + 0.04), prim, T1)
    elif k == 7:
        S(R * 1.14, (0, 0, hz + R * 0.15), cloth, T1, (1, 1, 0.8), seg=18)
        for i, (tx, ty) in enumerate(((0.0, 0.0), (0.35, 0.0), (-0.3, 0.2))):
            torus(R * 1.1, 0.04, (0, 0, hz + R * (0.05 + 0.2 * i)), prim if i != 1 else sec, T1, rot=(tx * 0.3, ty * 0.3, 0), seg=20, minor=8)
        S(R * 0.75, (0, 0, hz + R * 1.0 + 0.0), prim, T1, (1, 1, 0.7), seg=12)
        S(0.045, (R * 1.12, 0, hz + R * 0.15), m.gem(), T1, (0.5, 1, 1.4), seg=8)
        B((0.04, R * 1.4, R * 0.6), (R * 0.82, 0, hz - R * 0.55), prim if v == 1 else sec, T1, bevel=0.02)
        if v == 2: Co(0.05, 0.2, (0, 0, hz + R * 1.4), prim, T1, 8)
    elif k == 8:
        S(R * 1.18, (0, 0, hz), metal, T1, seg=20)
        S(R * 0.95, (R * 0.55, 0, hz + 0.0), m.glass(0.85), T1, (0.75, 1.05, 0.8), seg=16)
        for s in (-1, 1):
            Cy(0.05, 0.05, (0, s * R * 1.12, hz), prim, T1, 12, rot=(PI / 2, 0, 0))
        if v == 0: Cy(0.012, 0.22, (-0.05, 0.14, hz + R * 1.1), metal, T1, 6)
        if v == 1: B((0.3, 0.03, 0.07), (-0.02, 0, hz + R * 1.15), prim, T1, bevel=0.01)
        if v == 2:
            for s in (-1, 1): Co(0.04, 0.14, (-0.03, s * 0.1, hz + R * 1.1), sec, T1, 6)
        for s in (-1, 1): S(0.025, (R * 1.0, s * R * 0.36, hz + 0.02), m.glow(1.2), T1, seg=6) if False else None
    elif k == 9:
        S(R * 1.1, (0, 0, hz + 0.01), metal, T1, seg=18)
        B((0.03, R * 1.3, 0.05), (R * 1.0, 0, hz + 0.02), dark, T1, bevel=0.01)
        for s in (-1, 1): S(0.02, (R * 0.92, s * R * 0.32, hz + 0.02), m.glow(1.0), T1, seg=6)
        for i in range(4): Cy(0.016, 0.1 - 0.0 * i, (R * 1.0 - 0.01, 0, hz - 0.045 - 0.03 * i), dark, T1, 6, rot=(0, PI / 2, 0)) if False else None
        if v == 0:
            for i in range(6): S(0.05 * (1.1 - 0.12 * i), (-0.05 - 0.08 * i, 0, hz + R * 0.9 - 0.04 * i + 0.03), prim, T1, (1.2, 0.8, 1), seg=10)
        elif v == 1:
            Co(0.07, 0.3, (0, 0, hz + R + 0.1), prim, T1, 8)
        else:
            for s in (-1, 1): B((0.02, 0.16, 0.05), (-0.02, s * 0.14, hz + R * 0.9), prim, T1, rot=(s * -0.6, 0, 0), bevel=0.004)
            B((0.3, 0.03, 0.06), (-0.02, 0, hz + R + 0.04), sec, T1, bevel=0.01)

    # ---- arms ----
    ah = th * 0.8
    for s in (-1, 1):
        Cy(0.062, ah, (0, s * ay, top - 0.02 - ah / 2), prim if k == 2 else metal, T1, 12)
        S(0.065, (0.04, s * ay, top - 0.02 - ah), skin if k not in (8, 1) else metal, T1, seg=10)
    arm_hand = (0.05, -ay, top - 0.02 - ah)

    # ---- weapon (right hand) ----
    wx, wy = 0.10, -ay - 0.02
    hzw = arm_hand[2] + 0.02
    W = {"x": wx, "y": wy, "tip": 0.0, "mid": 0.0, "span": 0.0, "blade": False}
    z0 = base + 0.03
    def pole(L, rad=0.022, mat=None):
        Cy(rad, L, (wx, wy, z0 + L / 2), mat or sec, T1, 8)
        W["tip"] = z0 + L; W["mid"] = z0 + L * 0.8; W["span"] = L * 0.45
    if k in (0, 1, 4, 2, 7):
        bl = {0: 0.38, 1: 0.44, 4: 0.28, 2: 0.46, 7: 0.42}[k] * (0.9 + 0.1 * v)
        Cy(0.02, 0.1, (wx, wy, hzw), sec, T1, 8)
        B((0.045, 0.15, 0.03), (wx, wy, hzw + 0.06), gold if k in (1,) else metal, T1, bevel=0.006)
        S(0.03, (wx, wy, hzw - 0.06), m.gem(), T1, seg=8)
        z = hzw + 0.075
        if k in (2, 7):
            n, seg = 5, bl / 5; ang = 0.0; px, pz = wx, z
            for i in range(n):
                ang += (0.07 if k == 2 else 0.17) * (1 + i * 0.5) * (1 if k == 2 else 1)
                cx = px + math.sin(ang) * seg / 2; cz = pz + math.cos(ang) * seg / 2
                B((0.016, 0.05 if k == 2 else 0.065, seg * 1.05), (cx, wy, cz), metal, T1, rot=(0, ang, 0), bevel=0.003)
                px += math.sin(ang) * seg; pz += math.cos(ang) * seg
            W["tipx"] = px; W["tip"] = pz + 0.02
        else:
            B((0.016, 0.055, bl), (wx, wy, z + bl / 2), metal, T1, bevel=0.003)
            Co(0.03, 0.07, (wx, wy, z + bl + 0.03), metal, T1, 4) if False else B((0.016, 0.045, 0.05), (wx, wy, z + bl + 0.02), metal, T1, rot=(0, 0, 0), bevel=0.003)
            W["tip"] = z + bl + 0.05
        W["mid"] = z + bl * 0.5; W["span"] = bl * 0.9; W["blade"] = True
    elif k == 3:
        pole(0.78, 0.022, sec)
        Cy(0.1, 0.03, (wx, wy - 0.07, z0 + 0.66), metal, T1, 14, rot=(PI / 2, 0, 0))
        Co(0.03, 0.12, (wx, wy, z0 + 0.84), metal, T1, 6)
        B((0.03, 0.06, 0.1), (wx, wy + 0.06, z0 + 0.66), metal, T1, bevel=0.005)
        W["tip"] = z0 + 0.9
    elif k == 5:
        pole(1.0, 0.022, sec)
        B((0.035, 0.17, 0.15), (wx, wy - 0.09, z0 + 0.88), metal, T1, bevel=0.006)
        Co(0.045, 0.2, (wx, wy, z0 + 1.1), metal, T1, 6)
        B((0.035, 0.08, 0.05), (wx, wy + 0.06, z0 + 0.88), metal, T1, bevel=0.006)
        W["tip"] = z0 + 1.2
    elif k == 6:
        pole(0.72, 0.03, sec)
        B((0.17, 0.32, 0.17), (wx, wy, z0 + 0.74), metal, T1, bevel=0.025)
        for s in (-1, 1): B((0.19, 0.04, 0.19), (wx, wy + s * 0.16, z0 + 0.74), prim, T1, bevel=0.01)
        W["tip"] = z0 + 0.86
    elif k == 8:
        pole(0.95, 0.025, metal)
        torus(0.06, 0.012, (wx, wy, z0 + 0.98), metal, T1, rot=(0, PI / 2, 0), seg=16, minor=6)
        S(0.045, (wx, wy, z0 + 0.98), m.glow(1.6), T1, seg=10)
        W["tip"] = z0 + 1.05
    elif k == 9:
        pole(1.3, 0.024, sec)
        Co(0.045, 0.28, (wx, wy, z0 + 1.43), metal, T1, 8)
        Cy(0.1, 0.07, (wx, wy, z0 + 0.45), metal, T1, 12, r2=0.03) if False else Co(0.09, 0.1, (wx, wy, hzw + 0.1), metal, T1, 12, rot=(PI, 0, 0))
        pc = prim if v != 1 else sec
        B((0.012, 0.28, 0.12), (wx, wy - 0.15, z0 + 1.2), pc, T1, rot=(0, 0, 0), bevel=0.003)
        Co(0.06, 0.12, (wx, wy - 0.34, z0 + 1.2), pc, T1, 4, rot=(0, 0, PI / 2)) if False else None
        W["tip"] = z0 + 1.55

    # ---- shield (left hand) ----
    shape = {0: "oval", 1: ["round", "hex", "oval"][v], 2: None, 3: "round", 4: "tower", 5: ["round", None, "round"][v], 6: ["round", "hex", "round"][v],
             7: "round", 8: None, 9: ["hex", "oval", "round"][v]}[k]
    if k == 0: shape = ["oval", "hex", "round"][v]
    sr = {1: 0.26, 4: 0.22, 5: 0.14, 6: 0.17}.get(k, 0.18)
    sx, sy, sz = 0.17, ay + 0.04, base + lh + th * 0.42
    S(0.062, (0.1, ay, hand_z_ := top - 0.02 - ah), metal if k in (8, 1) else skin, T1, seg=8) if False else None
    SH = {"shape": shape, "sx": sx, "sy": sy, "sz": sz, "sr": sr}
    if shape:
        face = prim if (k + v) % 2 == 0 else sec
        if shape in ("round", "hex"):
            Cy(sr, 0.04, (sx, sy, sz), face, T1, 24 if shape == "round" else 6, rot=(0, PI / 2, 0))
            torus(sr, 0.018, (sx + 0.01, sy, sz), metal, T1, rot=(0, PI / 2, 0), seg=24 if shape == "round" else 6, minor=6)
        elif shape == "oval":
            S(sr, (sx, sy, sz - 0.02), face, T1, (0.18, 0.85, 1.3), seg=16)
        else:
            B((0.045, sr * 1.7, sr * 2.0), (sx, sy, sz), face, T1, bevel=0.02)
            B((0.055, sr * 1.8, 0.03), (sx, sy, sz + sr), metal, T1, bevel=0.005); B((0.055, sr * 1.8, 0.03), (sx, sy, sz - sr), metal, T1, bevel=0.005)
        S(sr * 0.28, (sx + 0.03, sy, sz), metal if k != 1 else gold, T1, (0.5, 1, 1), seg=10)
        if k in (0, 9, 6):
            B((0.025, sr * 0.22, sr * 1.5), (sx + 0.03, sy, sz), cloth, T1, bevel=0.004)
        if k == 1:
            B((0.03, 0.05, sr * 1.3), (sx + 0.04, sy, sz), gold, T1, bevel=0.004); B((0.03, sr * 1.0, 0.05), (sx + 0.04, sy, sz + 0.04), gold, T1, bevel=0.004)
    elif k in (2, 8):
        pass

    # ---- extras per type at tier 1 ----
    if k == 8:
        B((0.14, 0.26, 0.3), (-0.2, 0, top - 0.17), metal, T1, bevel=0.03)
        for s in (-1, 1): Cy(0.035, 0.2, (-0.28, s * 0.07, top - 0.1), m.glow(1.3), T1, 8)
        S(0.06, (0.17, 0, top - 0.14), m.glow(1.3), T1, (0.4, 1, 1), seg=8)
    if k == 7:
        torus(0.2, 0.04, (0, 0, top - 0.02), prim, T1, seg=20, minor=8)
        B((0.03, 0.12, 0.2), (0.16, 0.07, base + lh), prim, T1, rot=(0, 0.1, 0), bevel=0.008)
    if k == 2:
        B((0.03, 0.32, 0.16), (0.15, 0, base + lh + 0.02), sec, T1, bevel=0.008)
        for s in (-1, 1): B((0.03, 0.1, 0.16), (0.14, s * 0.1, base + lh - 0.07), sec, T1, bevel=0.008)
    if k == 4:
        Cy(0.2, 0.06, (0, 0, base + lh + 0.03), prim, T1, 16, r2=0.24) if False else None
        for s in (-1, 1): S(0.1, (0, s * (ay - 0.02), top - 0.03), metal, T1, (1, 1, 0.7), seg=10)
    if k == 3:
        Cy(0.2, 0.04, (0, 0, top - 0.02), sec, T1, 14, r2=0.22)
    if k == 6:
        for s in (-1, 1): S(0.06, (0.0, s * 0.12, base + lh), metal, T1, (1.5, 1, 0.8), seg=8)

    # ============ TIER 2: gold trim, belt, bracers ============
    wz = base + lh + 0.025
    B((0.31, bw + 0.03, 0.055), (0, 0, wz + 0.02), gold, T2, bevel=0.01)
    B((0.045, 0.1, 0.075), (0.16, 0, wz + 0.02), gold, T2, bevel=0.01)
    gem_mesh(0.035, (0.19, 0, wz + 0.02), m.gem(), T2, stretch=1.2)
    for s in (-1, 1):
        Cy(0.07, 0.1, (0, s * ay, top - 0.02 - ah + 0.1), gold, T2, 14)
        Cy(0.066, 0.025, (0, s * ay, top - 0.02 - 0.02), gold, T2, 14)
    torus(R * 1.02, 0.014, (0, 0, hz - R * 0.45), gold, T2, seg=24, minor=6)
    torus(0.4, 0.014, (0, 0, base + 0.03), gold, T2, seg=40, minor=6)
    B((0.03, 0.07, th * 0.95), (0.166, 0, base + lh + th / 2 - 0.01), gold, T2, bevel=0.004) if False else None
    for s in (-1, 1): B((0.035, 0.012, th * 0.88), (0.167, s * bw * 0.28, base + lh + th / 2), gold, T2, bevel=0.003)
    if shape in ("round", "hex"):
        torus(sr * 1.07, 0.012, (sx + 0.015, sy, sz), gold, T2, rot=(0, PI / 2, 0), seg=24 if shape == "round" else 6, minor=6)
    elif shape:
        S(0.03, (sx + 0.04, sy, sz + sr * 0.6), m.gem(), T2, seg=8)
    # ============ TIER 3: pauldrons, cape, runes, bigger weapon / shield ============
    for s in (-1, 1):
        S(0.13, (0, s * (ay - 0.01), top - 0.0), metal, T3, (1.0, 1.0, 0.75), seg=14)
        torus(0.1, 0.014, (0, s * (ay - 0.01), top - 0.03), gold, T3, rot=(0.0, 0.0, 0), seg=18, minor=6)
        n = 3 if (k + v) % 2 else 0
        for j in range(n): Co(0.025, 0.09, (0, s * (ay + 0.03 * (j - 1) + 0.0), top + 0.08 - 0.01 * (j == 1)), gold, T3, 6)
        if n == 0: S(0.035, (0.03, s * (ay + 0.05), top + 0.03), m.gem(), T3, seg=8)
    ch = th + lh * 0.9
    B((0.035, bw + 0.08, ch), (-0.17, 0, base + lh + th - ch / 2 + 0.03), cloth, T3, rot=(0, -0.12, 0), bevel=0.012)
    B((0.045, bw + 0.1, 0.07), (-0.16, 0, top + 0.02), prim, T3, rot=(0, -0.12, 0), bevel=0.015)
    for s in (-1, 1): S(0.04, (-0.1, s * (bw / 2 + 0.01), top + 0.02), gold, T3, seg=8)
    rune_ring(0.33, 10, 0.045, base + 0.02, m.glow(1.5), T3)
    rune(c.seed * 3 + 1, 0.06, (0.18, 0, base + lh + th * 0.55), m.glow(1.6), T3, rot=(PI / 2, 0, PI / 2))
    if shape:
        rune(c.seed * 3 + 5, sr * 0.28, (sx + 0.05, sy, sz + sr * 0.55), m.glow(1.6), T3, rot=(PI / 2, 0, PI / 2))
        if shape in ("round", "hex"):
            torus(sr * 1.22, 0.022, (sx, sy, sz), metal, T3, rot=(0, PI / 2, 0), seg=24 if shape == "round" else 6, minor=6)
            for i in range(6):
                a = i * PI / 3 + 0.3
                Co(0.025, 0.08, (sx + 0.0, sy + math.cos(a) * sr * 1.28, sz + math.sin(a) * sr * 1.28), gold, T3, 6, rot=(a - PI / 2 if False else 0, 0, 0)) if False else S(0.03, (sx, sy + math.cos(a) * sr * 1.24, sz + math.sin(a) * sr * 1.24), gold, T3, seg=6)
        else:
            torus(sr * 1.0, 0.02, (sx + 0.03, sy, sz), gold, T3, rot=(0, PI / 2, 0), seg=16, minor=6)
    else:
        Cy(0.014, 0.7, (-0.26, -0.25, base + 0.45), metal, T3, 6)
        B((0.01, 0.2, 0.34), (-0.26, -0.15, base + 0.62), prim, T3, bevel=0.003)
        Co(0.03, 0.06, (-0.26, -0.25, base + 0.83), gold, T3, 6)
    # bigger weapon: extension + ornaments
    wt = W["tip"]
    Co(0.05, 0.22, (wx, wy, wt + 0.1), metal, T3, 6)
    for s in (-1, 1): Co(0.025, 0.14, (wx, wy + s * 0.07, wt - 0.02), gold, T3, 6, rot=(s * -1.0, 0, 0))
    S(0.04, (wx, wy, W["mid"] - 0.12 if not W["blade"] else hzw + 0.06), m.gem(), T3, seg=8)
    # ============ TIER 4: orbiting gems + rings, glowing weapon ============
    torus(0.52, 0.012, (0, 0, 0.55), gold, T4, rot=(0.35, 0.18, 0), seg=56, minor=6)
    torus(0.46, 0.01, (0, 0, 0.5), metal, T4, rot=(-0.3, 0.4, 0), seg=56, minor=6)
    for i in range(8):
        a = i * PI / 4 + 0.3
        gz = 0.52 + 0.14 * math.sin(a * 2) + 0.05 * (i % 3)
        gem_mesh(0.045 + 0.01 * (i % 2), (math.cos(a) * 0.5, math.sin(a) * 0.5, gz), m.gem(1.6), T4, stretch=1.5, rot=(0, 0, a))
    S(0.07, (wx, wy, wt + 0.24), m.glow(2.2), T4, seg=12)
    torus(0.07, 0.01, (wx, wy, wt + 0.12), m.glow(2.0), T4, seg=16, minor=6)
    if W["blade"]:
        B((0.024, 0.026, W["span"] * 0.85), (wx + 0.012, wy, W["mid"]), m.glow(2.0), T4, bevel=0.002) if k not in (2, 7) else S(0.04, (wx, wy, W["mid"]), m.glow(1.6), T4, (1, 1, 1.5), seg=8)
    else:
        Cy(0.034, W["span"], (wx, wy, W["mid"] - W["span"] / 2 + 0.05), m.glow(1.6), T4, 10)
    if shape:
        S(sr * 0.2, (sx + 0.045, sy, sz), m.glow(2.0), T4, (0.5, 1, 1), seg=10)
    for s in (-1, 1): S(0.03, (R * 0.0 + R * 0.95, s * R * 0.36, hz + 0.02), m.glow(2.0), T4, seg=6) if k in (0, 1, 9) else None
    torus(0.4, 0.014, (0, 0, base + 0.06), m.glow(2.0), T4, seg=48, minor=6)
    # ============ TIER 5: LEGENDARY ============
    gl = m.glass(0.6); gl2 = m.glass(0.42)
    for s in (-1, 1):
        px, pz = -0.2, top - 0.08
        for i in range(7):
            a = math.radians(12 + i * 13)
            L = (0.34 + 0.34 * math.sin((i + 1.0) / 7 * 2.0 + 0.2)) * 1.0
            L = 0.75 - 0.065 * i if i < 5 else 0.5 - 0.06 * (i - 5)
            dy, dz = math.sin(a) * s, math.cos(a)
            o = S(0.1, (px - 0.02 * i, s * 0.06 + dy * L / 2, pz + dz * L / 2), gl if i % 2 == 0 else gl2, T5, (0.1, 0.85, L / 0.2), seg=10)
            o.rotation_euler = (-s * a, 0.0, 0.0)
        S(0.07, (px, s * 0.08, pz), gl, T5, (0.5, 1.2, 1.0), seg=8)
    # crown floating above, halo behind head
    cz = hz + R + 0.24
    torus(0.115, 0.016, (0, 0, cz), gold, T5, seg=24, minor=6)
    for i in range(8):
        a = i * PI / 4
        Co(0.022, 0.085 + 0.03 * (i % 2), (math.cos(a) * 0.115, math.sin(a) * 0.115, cz + 0.05), gold, T5, 5)
    gem_mesh(0.04, (0.115, 0, cz + 0.03), m.gem(2.2), T5, stretch=1.4)
    torus(0.27, 0.017, (-0.16, 0, hz + 0.04), m.glow(3.0), T5, rot=(0, PI / 2, 0), seg=40, minor=8)
    torus(0.33, 0.008, (-0.17, 0, hz + 0.04), gold, T5, rot=(0, PI / 2, 0), seg=40, minor=6)
    torus(0.5, 0.02, (0, 0, base + 0.09), m.glow(3.0), T5, seg=56, minor=8)
    for i in range(26):
        a = c.uni(0, 2 * PI); rr = c.uni(0.3, 0.68); zz = c.uni(0.1, 1.3)
        sz_ = c.uni(0.012, 0.03)
        if i % 3 == 0: gem_mesh(sz_ * 1.3, (math.cos(a) * rr, math.sin(a) * rr, zz), m.glow(3.0), T5, stretch=1.3)
        else: S(sz_, (math.cos(a) * rr, math.sin(a) * rr, zz), m.glow(3.0), T5, seg=6)
    S(0.06, (wx, wy, wt + 0.24), m.glow(3.5), T5, (1.5, 1.5, 1.5), seg=10)

looks.run("knights", "avatar", build, NOUNS, default_seeds=range(0, 30), tags=("avatar", "warrior"))
