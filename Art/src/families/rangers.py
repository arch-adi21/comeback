"""Rangers: a family of 30 chunky collectible-toy adventurers and makers. 12 sub-types by seed, palette and rng vary the rest."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from looks import *
import looks
import bpy
from mathutils import Vector

NOUNS = ["Ranger", "Rogue", "Pirate", "Explorer", "Aviator", "Monk", "Scout", "Tinkerer"]
PI = math.pi

def S(r, loc, mat, par, sc=(1, 1, 1), seg=14):
    return sphere(r, loc, mat, par, scale=sc, seg=seg)

def Bx(size, loc, mat, par, rot=(0, 0, 0)):
    return box(size, loc, mat, par, bevel=0, rot=rot)

def Cy(r, h, loc, mat, par, rot=(0, 0, 0), r2=None, verts=14):
    return cyl(r, h, loc, mat, par, verts=verts, bevel=0, rot=rot, r2=r2)

def Tr(R, r, loc, mat, par, rot=(0, 0, 0), seg=28, minor=8):
    return torus(R, r, loc, mat, par, rot=rot, seg=seg, minor=minor)

def Sg(p0, p1, r, mat, par, verts=8):
    p0 = Vector(p0); p1 = Vector(p1); d = p1 - p0
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, vertices=verts, location=(p0 + p1) / 2)
    o = bpy.context.object
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return M._finish(o, mat, par, smooth=verts > 8, bevel=0)

def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))

def build(c):
    m = c.m
    root = c.root("rangers")
    root.rotation_euler = (0, 0, math.radians(20))
    t1, t2, t3, t4, t5 = [c.tier(i) for i in range(1, 6)]
    kind = c.seed % 12
    leather = m.custom("Leather", (0.36, 0.21, 0.10), 0, 0.8)
    dark = m.custom("Dark", (0.05, 0.05, 0.07), 0, 0.5)
    white = m.custom("White", (0.94, 0.94, 0.90), 0, 0.7)
    straw = m.custom("Straw", (0.92, 0.76, 0.36), 0, 0.9)
    skin, metal, stone2 = m.skin(), m.metal(), m.stone2()
    pool = [m.primary(), m.cloth(), m.secondary()]
    body = c.pick(pool)
    trim = c.pick([x for x in pool + [leather] if x is not body])
    hatm = c.pick(pool + [leather])
    bootm = c.pick([leather, dark, trim])
    coat_var = c.uni(-0.04, 0.06)
    extra_pack = c.chance(0.5)
    extra_scarf = c.chance(0.45)
    wing_n = c.pick([6, 7])
    if kind in (8, 9): body = white
    if kind == 5: body = c.pick([m.cloth(), m.custom("Ochre", (0.8, 0.45, 0.12), 0, 0.9)])
    if kind == 11: hatm = straw
    coat_base = {0: .22, 1: .2, 2: .3, 3: .1, 4: .12, 5: .38, 6: .08, 7: .14, 8: .26, 9: .05, 10: .34, 11: .1}[kind]
    coat_len = min(0.38, max(0.0, coat_base + coat_var))
    HT = {0: .97, 1: .96, 2: .98, 3: .99, 4: .93, 5: .92, 6: .94, 7: 1.0, 8: 1.13, 9: 1.0, 10: .98, 11: .99}
    hat_top = HT[kind]
    shoulderR, shoulderL = (0, 0.2, 0.54), (0, -0.2, 0.54)
    hR = (0.12, 0.28, 0.38)
    hL = (0.08, -0.26, 0.36)
    if kind == 4: hR = (0.13, 0.27, 0.6)
    if kind == 6: hR = (0.18, 0.14, 0.7)
    if kind == 10: hR = (0.14, 0.28, 0.58)
    ytip = 0.3

    # ---- plinth ----
    cyl(0.42, 0.06, (0, 0, 0.03), stone2, t1, verts=28, bevel=0.008)
    Cy(0.36, 0.02, (0, 0, 0.07), m.stone(), t1, verts=28)

    # ---- chunky figure ----
    for sy in (-1, 1):
        Cy(0.062, 0.18, (0, sy * 0.09, 0.15), body if kind != 9 else white, t1)
        S(0.075, (0.04, sy * 0.09, 0.11), bootm, t1, sc=(1.45, 1, 0.85))
    S(0.2, (0, 0, 0.42), body, t1, sc=(0.85, 1.0, 1.1), seg=18)
    if coat_len > 0.08:
        Cy(0.19, 0.0, (0, 0, 0.0), body, t1) if False else None
        o = Cy(0.27 if coat_len > 0.3 else 0.24, coat_len, (0, 0, 0.42 - coat_len / 2 + 0.01), body, t1, r2=0.19, verts=18)
    # arms
    for sh, hd in ((shoulderR, hR), (shoulderL, hL)):
        Sg(sh, hd, 0.05, body, t1)
        S(0.056, hd, skin, t1)
        S(0.055, sh, body, t1)
    # head
    S(0.17, (0, 0, 0.74), skin, t1, sc=(1, 1.05, 1), seg=20)
    for sy in (-1, 1):
        S(0.032, (0.148, sy * 0.065, 0.76), white, t1, seg=10)
        S(0.02, (0.172, sy * 0.065, 0.76), dark, t1, seg=8)
    S(0.026, (0.172, 0, 0.725), skin, t1, seg=10)
    S(0.02, (0.16, 0, 0.685), dark, t1, sc=(0.4, 1.8, 0.45), seg=8)

    tip = (0.12, ytip, 0.8)
    badge = (0.15, 0, hat_top - 0.07)

    # ---- sub-types (tier 1: signature headgear and prop) ----
    if kind == 0:  # forest ranger: hood + bow + quiver
        S(0.21, (-0.06, 0, 0.76), body, t1, seg=18)
        Cy(0.1, 0.2, (-0.12, 0, 0.93), body, t1, rot=(0, -0.5, 0), r2=0.0)
        pts = []
        for i in range(9):
            u = math.radians(-78 + i * 19.5)
            pts.append((0.1 + 0.17 * math.cos(u), ytip, 0.45 + 0.41 * math.sin(u) / math.sin(math.radians(78))))
        for a, b in zip(pts, pts[1:]): Sg(a, b, 0.018, leather, t1, verts=6)
        Sg(pts[0], pts[-1], 0.005, white, t1, verts=4)
        Cy(0.045, 0.3, (-0.22, -0.08, 0.5), leather, t1, rot=(0, 0.35, 0))
        for i in range(3):
            Sg((-0.26 + i * .01, -0.08 + (i - 1) * 0.025, 0.58), (-0.3, -0.08 + (i - 1) * 0.03, 0.72), 0.01, hatm, t1, verts=6)
        tip = (0.27, ytip, 0.45)
    elif kind == 1:  # rogue: hood, mask, daggers
        S(0.21, (-0.06, 0, 0.76), body, t1, seg=18)
        Cy(0.1, 0.18, (-0.13, 0, 0.92), body, t1, rot=(0, -0.7, 0), r2=0.0)
        S(0.177, (0, 0, 0.765), dark, t1, sc=(1.0, 1.06, 0.2), seg=18)
        Bx((0.026, 0.02, 0.22), (0.12, ytip, 0.56), metal, t1)
        Bx((0.02, 0.08, 0.025), (0.12, ytip, 0.45), leather, t1)
        Bx((0.02, 0.02, 0.17), (0.08, -0.26, 0.26), metal, t1)
        Bx((0.02, 0.07, 0.025), (0.08, -0.26, 0.36), leather, t1)
        Bx((0.03, 0.04, 0.16), (-0.02, 0.2, 0.2), metal, t1, rot=(0.2, 0, 0))
        tip = (0.12, ytip, 0.68)
    elif kind == 2:  # pirate: tricorn, parrot, cutlass, eyepatch
        Cy(0.3, 0.035, (0, 0, 0.85), hatm, t1, verts=3, rot=(0, 0, PI))
        Cy(0.15, 0.09, (0, 0, 0.9), hatm, t1, verts=14)
        Tr(0.15, 0.012, (0, 0, 0.88), metal, t1)
        S(0.036, (0.15, -0.065, 0.76), dark, t1, sc=(0.6, 1, 1), seg=8)
        red = m.custom("ParrotRed", (0.9, 0.12, 0.1), 0, 0.6)
        blu = m.custom("ParrotBlue", (0.15, 0.4, 0.95), 0, 0.6)
        S(0.065, (-0.02, -0.2, 0.67), red, t1, sc=(0.8, 0.8, 1.3))
        S(0.04, (0.01, -0.2, 0.75), red, t1)
        Cy(0.015, 0.05, (0.055, -0.2, 0.745), straw, t1, rot=(0, PI / 2, 0), r2=0.0, verts=8)
        Sg((-0.05, -0.2, 0.62), (-0.12, -0.2, 0.5), 0.02, blu, t1)
        S(0.05, (-0.03, -0.26, 0.67), blu, t1, sc=(0.8, 0.3, 1.2))
        Sg((0.12, ytip, 0.45), (0.17, ytip + 0.01, 0.65), 0.018, metal, t1)
        Sg((0.17, ytip + 0.01, 0.65), (0.26, ytip + 0.01, 0.8), 0.016, metal, t1)
        Cy(0.05, 0.012, (0.12, ytip, 0.45), metal, t1)
        tip = (0.26, ytip + 0.01, 0.8)
    elif kind == 3:  # explorer: pith helmet, backpack + bedroll, lantern
        S(0.19, (0, 0, 0.86), hatm, t1, sc=(1, 1, 0.75), seg=18)
        Cy(0.27, 0.025, (0, 0, 0.83), hatm, t1, verts=22)
        Tr(0.18, 0.015, (0, 0, 0.87), leather, t1)
        Bx((0.18, 0.3, 0.3), (-0.26, 0, 0.42), leather, t1)
        Cy(0.075, 0.34, (-0.26, 0, 0.62), trim, t1, rot=(PI / 2, 0, 0))
        Tr(0.04, 0.008, (0.12, ytip, 0.32), metal, t1, rot=(PI / 2, 0, 0))
        Cy(0.05, 0.02, (0.12, ytip, 0.26), metal, t1)
        Cy(0.045, 0.09, (0.12, ytip, 0.2), m.glow(1.2), t1, verts=10)
        Cy(0.05, 0.02, (0.12, ytip, 0.14), metal, t1)
        tip = (0.12, ytip, 0.2)
    elif kind == 4:  # aviator: cap, goggles, flying scarf, toy plane
        S(0.186, (0, 0, 0.84), leather, t1, sc=(1, 1.02, 0.8), seg=18)
        Tr(0.176, 0.014, (0, 0, 0.82), dark, t1)
        for sy in (-1, 1):
            Tr(0.05, 0.016, (0.14, sy * 0.075, 0.87), metal, t1, rot=(0, PI / 2, 0), minor=8)
            Cy(0.045, 0.012, (0.145, sy * 0.075, 0.87), m.glass(0.6), t1, rot=(0, PI / 2, 0), verts=12)
        Tr(0.16, 0.04, (0, 0, 0.6), trim, t1)
        Bx((0.34, 0.09, 0.025), (-0.3, 0.05, 0.62), trim, t1, rot=(0, 0.15, 0.1))
        px, pz = 0.16, 0.76
        Cy(0.032, 0.22, (px, ytip, pz), m.primary(), t1, rot=(0, PI / 2, 0))
        Bx((0.1, 0.36, 0.012), (px, ytip, pz - 0.02), white, t1)
        Bx((0.1, 0.36, 0.012), (px, ytip, pz + 0.04), white, t1)
        Bx((0.05, 0.012, 0.08), (px - 0.11, ytip, pz + 0.03), trim, t1)
        Bx((0.012, 0.11, 0.02), (px + 0.115, ytip, pz), metal, t1)
        tip = (px, ytip, pz + 0.08)
    elif kind == 5:  # monk: bald, staff with ring, prayer beads, long robe
        Sg((0.1, ytip, 0.06), (0.1, ytip, 1.0), 0.02, leather, t1)
        Tr(0.07, 0.014, (0.1, ytip, 1.03), metal, t1, rot=(PI / 2, 0, 0))
        for i in range(11):
            a = -1.3 + i * 0.26
            S(0.022, (0.17 * math.cos(a) + 0.02, 0.2 * math.sin(a), 0.56 - 0.1 * math.cos(a)), leather if i % 2 else metal, t1, seg=8)
        S(0.03, (0.2, 0, 0.44), m.glow(1.0), t1, seg=8)
        Cy(0.1, 0.03, (0, 0, 0.9), trim, t1) if False else None
        tip = (0.1, ytip, 1.03)
        badge = (0.19, 0, 0.5)
    elif kind == 6:  # scout: campaign hat, binoculars, neckerchief
        Cy(0.26, 0.02, (0, 0, 0.83), hatm, t1, verts=22)
        Cy(0.14, 0.1, (0, 0, 0.88), hatm, t1, r2=0.12)
        Tr(0.14, 0.012, (0, 0, 0.865), leather, t1)
        Cy(0.16, 0.04, (0.0, 0, 0.6), trim, t1, verts=16) if False else None
        Tr(0.16, 0.035, (0, 0, 0.6), trim, t1)
        Cy(0.09, 0.02, (0.18, 0, 0.5), trim, t1, verts=3, rot=(0, 1.2, PI))
        for sy in (-1, 1):
            Cy(0.04, 0.14, (0.22, sy * 0.05, 0.76), dark, t1, rot=(0, PI / 2, 0))
            Cy(0.03, 0.01, (0.295, sy * 0.05, 0.76), m.glow(1.0), t1, rot=(0, PI / 2, 0), verts=10)
        Bx((0.03, 0.05, 0.03), (0.22, 0, 0.76), dark, t1)
        Bx((0.14, 0.1, 0.16), (-0.24, 0, 0.42), leather, t1)
        tip = (0.3, 0, 0.76)
    elif kind == 7:  # tinkerer: cap with goggles on top, gear pack, wrench
        S(0.186, (0, 0, 0.84), hatm, t1, sc=(1, 1.02, 0.8), seg=18)
        for sy in (-1, 1):
            Tr(0.05, 0.016, (0.02, sy * 0.07, 0.96), metal, t1, rot=(0.9, 0, 0), minor=8)
            Cy(0.045, 0.012, (0.02, sy * 0.07, 0.96), m.glass(0.6), t1, rot=(0.9, 0, 0), verts=12)
        Cy(0.1, 0.035, (-0.22, 0, 0.5), metal, t1, rot=(0, PI / 2, 0))
        for i in range(8):
            a = i * PI / 4
            Bx((0.035, 0.035, 0.035), (-0.22, 0.115 * math.cos(a), 0.5 + 0.115 * math.sin(a)), metal, t1, rot=(a, 0, 0))
        Cy(0.04, 0.045, (-0.22, 0, 0.5), m.glow(1.0), t1, rot=(0, PI / 2, 0), verts=10)
        Bx((0.12, 0.2, 0.2), (-0.2, 0, 0.35), leather, t1)
        Sg((0.12, ytip, 0.38), (0.12, ytip, 0.74), 0.024, metal, t1)
        Tr(0.05, 0.02, (0.12, ytip, 0.8), metal, t1, rot=(PI / 2, 0, 0))
        tip = (0.12, ytip, 0.82)
    elif kind == 8:  # chef: tall hat, apron, ladle
        Cy(0.145, 0.07, (0, 0, 0.87), white, t1)
        for i in range(6):
            a = i * PI / 3
            S(0.07, (0.09 * math.cos(a), 0.09 * math.sin(a), 1.0), white, t1)
        S(0.1, (0, 0, 1.04), white, t1)
        Bx((0.02, 0.24, 0.3), (0.185, 0, 0.36), white, t1)
        for i in range(3): S(0.014, (0.185, 0.06, 0.52 - i * 0.07), metal, t1, seg=6)
        Sg((0.12, ytip, 0.34), (0.12, ytip, 0.8), 0.016, metal, t1)
        S(0.06, (0.12, ytip, 0.84), metal, t1, sc=(1, 1, 0.6))
        tip = (0.12, ytip, 0.84)
    elif kind == 9:  # astronaut: bubble helmet, backpack, flag
        S(0.25, (0, 0, 0.76), m.custom("Visor", (0.75, 0.92, 1.0), 0, 0.05, emit=(0.5, 0.7, 1.0), strength=0.15, alpha=0.28), t1, seg=20)
        Tr(0.19, 0.04, (0, 0, 0.6), metal, t1)
        Bx((0.2, 0.32, 0.34), (-0.27, 0, 0.44), white, t1)
        Cy(0.05, 0.1, (-0.27, 0.1, 0.46), m.primary(), t1, rot=(0, PI / 2, 0))
        Sg((0.12, 0.28, 0.38), (0.12, 0.28, 1.02), 0.012, metal, t1)
        Bx((0.012, 0.2, 0.13), (0.12, 0.39, 0.95), m.primary(), t1)
        S(0.03, (0.12, 0.39, 0.95), white, t1, seg=8)
        tip = (0.12, 0.39, 0.95)
        badge = (0.19, 0.1, 0.5)
    elif kind == 10:  # detective: fedora, long coat, magnifier
        Cy(0.27, 0.02, (0, 0, 0.83), hatm, t1, verts=22)
        Cy(0.15, 0.13, (0, 0, 0.9), hatm, t1, r2=0.13)
        Tr(0.145, 0.014, (0, 0, 0.87), dark, t1)
        for sy in (-1, 1): Bx((0.05, 0.04, 0.1), (0.04, sy * 0.13, 0.62), body, t1, rot=(sy * 0.4, 0, 0))
        Sg(hR, (0.2, 0.3, 0.66), 0.018, leather, t1)
        Tr(0.075, 0.016, (0.2, 0.3, 0.74), metal, t1, rot=(0, PI / 2, 0))
        Cy(0.07, 0.01, (0.2, 0.3, 0.74), m.glass(0.5), t1, rot=(0, PI / 2, 0))
        tip = (0.2, 0.3, 0.74)
    elif kind == 11:  # farmer: straw hat, overalls, pitchfork
        Cy(0.36, 0.03, (0, 0, 0.83), straw, t1, r2=0.2, verts=24)
        Cy(0.14, 0.1, (0, 0, 0.9), straw, t1, r2=0.12)
        Tr(0.14, 0.016, (0, 0, 0.87), m.custom("HatBand", (0.8, 0.15, 0.12), 0, 0.8), t1)
        Bx((0.02, 0.2, 0.2), (0.17, 0, 0.4), trim, t1)
        for sy in (-1, 1): Sg((0.17, sy * 0.08, 0.5), (0.0, sy * 0.15, 0.64), 0.02, trim, t1, verts=6)
        Sg((0.12, ytip, 0.06), (0.12, ytip, 0.85), 0.02, leather, t1)
        Bx((0.02, 0.15, 0.025), (0.12, ytip, 0.85), metal, t1)
        for k in (-1, 0, 1): Sg((0.12, ytip + k * 0.06, 0.85), (0.12, ytip + k * 0.06, 1.0), 0.012, metal, t1, verts=6)
        tip = (0.12, ytip, 1.0)

    # extras that vary the silhouette (kept off the types that already carry a pack or scarf)
    if extra_pack and kind in (0, 1, 2, 5, 8, 10, 11):
        Bx((0.1, 0.22, 0.17), (-0.21, 0, 0.4), leather, t1)
        Bx((0.02, 0.1, 0.06), (-0.27, 0, 0.42), metal, t1)
    if extra_scarf and kind in (0, 1, 2, 7, 10, 11, 3):
        Tr(0.16, 0.04, (0, 0, 0.6), trim, t1)
        Bx((0.04, 0.08, 0.2), (-0.13, 0.1, 0.5), trim, t1, rot=(0, -0.3, 0))

    # ================= TIER 2: trims, belt, bracers =================
    S(0.2, (0, 0, 0.34), trim, t2, sc=(0.89, 1.0, 0.17), seg=18)
    Bx((0.03, 0.07, 0.06), (0.176, 0, 0.34), metal, t2)
    for sh, hd in ((shoulderR, hR), (shoulderL, hL)):
        Sg(lerp(sh, hd, 0.5), lerp(sh, hd, 0.82), 0.064, trim, t2, verts=10)
        Tr(0.062, 0.01, lerp(sh, hd, 0.5), metal, t2, rot=(0, 0, 0), seg=14, minor=6) if False else None
    for sy in (-1, 1):
        Cy(0.075, 0.035, (0.0, sy * 0.09, 0.19), trim, t2)
        Cy(0.077, 0.01, (0.0, sy * 0.09, 0.205), metal, t2)
    gem_mesh(0.032, badge, m.gem(), t2, stretch=1.3)
    if coat_len > 0.12:
        Cy(0.27 if coat_len > 0.3 else 0.24, 0.02, (0, 0, 0.42 - coat_len + 0.02), trim, t2, r2=0.265 if coat_len > 0.3 else 0.235)
    for i in range(3):
        S(0.016, (0.2, 0, 0.46 - i * 0.05), metal, t2, seg=6)

    # ================= TIER 3: mantle, runes, gadget glow =================
    cape_c = c.pick([m.primary(), m.secondary(), m.cloth()])
    if cape_c is body: cape_c = trim
    Bx((0.03, 0.4, 0.5), (-0.25 if kind in (3, 7, 9, 6) else -0.19, 0, 0.4), cape_c, t3, rot=(0, 0.12, 0))
    for sy in (-1, 1):
        S(0.095, (0, sy * 0.23, 0.6), cape_c, t3, sc=(1, 1, 0.65))
        S(0.02, (0.0, sy * 0.3, 0.64), metal, t3, seg=6)
    Tr(0.2, 0.025, (0, 0, 0.6), metal, t3, seg=24)
    gem_mesh(0.04, (0.19, 0, 0.55), m.gem(1.4), t3, stretch=1.4)
    rune_ring(0.36, 10, 0.05, 0.11, m.glow(), t3)
    gem_mesh(0.045, (tip[0], tip[1], tip[2] + 0.05), m.glow(1.8), t3, stretch=1.4)

    # ================= TIER 4: orbiting gems and rings, brighter prop =================
    Tr(0.47, 0.012, (0, 0, 0.56), metal, t4, rot=(0.35, 0.1, 0), seg=48)
    Tr(0.42, 0.01, (0, 0, 0.56), m.glow(1.5), t4, rot=(-0.3, 0.25, 0.4), seg=48)
    for i in range(6):
        a = i * PI / 3
        p = Vector((0.47 * math.cos(a), 0.47 * math.sin(a), 0))
        p = Vector((p.x, p.y * math.cos(0.35) - 0, 0.56 + p.y * math.sin(0.35)))
        gem_mesh(0.045, p, m.gem(1.6), t4, stretch=1.5, rot=(0, 0, a))
    for i in range(4):
        a = i * PI / 2 + 0.7
        x, y = 0.42 * math.cos(a), 0.42 * math.sin(a)
        S(0.028, (x, y * math.cos(0.3), 0.56 + y * math.sin(-0.3) + x * 0.0), m.glow(2.2), t4, seg=8)
    gem_mesh(0.085, (tip[0], tip[1], tip[2] + 0.12), m.gem(3.0), t4, stretch=1.5)
    S(0.1, (tip[0], tip[1], tip[2] + 0.12), m.glow(0.8), t4, seg=10) if False else None
    Tr(0.075, 0.008, (tip[0], tip[1], tip[2] + 0.12), m.glow(2.5), t4, rot=(0.5, 0.4, 0), seg=20, minor=6)

    # ================= TIER 5: LEGENDARY wings, halo, aura =================
    acc = c.pal["accent"]
    glass = m.custom("Wing", acc, 0, 0.3, emit=acc, strength=1.4, alpha=0.5)
    glassb = m.custom("WingB", (1, 1, 1), 0, 0.3, emit=acc, strength=2.0, alpha=0.75)
    for sy in (-1, 1):
        wg = group("wing%d" % sy, t5)
        wg.location = (-0.2, 0, 0.5)
        wg.rotation_euler = (0, 0, sy * 0.95)
        for i in range(wing_n):
            th = 0.15 + i * (1.45 / wing_n)
            L = 0.8 - 0.05 * i
            d = Vector((0, sy * math.sin(th), math.cos(th)))
            f = S(L / 2, tuple(d * (L / 2) + Vector((0, sy * 0.05, 0.05))), glass, wg, sc=(0.07 / (L / 2) * 1.0, 0.16 / (L / 2), 1.0), seg=10)
            f.rotation_euler = (-sy * th, 0, 0)
        for i in range(wing_n - 2):
            th = 0.3 + i * (1.2 / wing_n)
            L = 0.38 - 0.03 * i
            d = Vector((0.01, sy * math.sin(th), math.cos(th)))
            f = S(L / 2, tuple(d * (L / 2) + Vector((0.02, sy * 0.05, 0.05))), glassb, wg, sc=(0.07 / (L / 2), 0.12 / (L / 2), 1.0), seg=10)
            f.rotation_euler = (-sy * th, 0, 0)
    hz = hat_top + 0.09
    Tr(0.16, 0.02, (0, 0, hz), m.glow(3.0), t5, seg=32)
    for i in range(5):
        a = i * 2 * PI / 5
        gem_mesh(0.03, (0.16 * math.cos(a), 0.16 * math.sin(a), hz + 0.03), m.gem(2.5), t5, stretch=1.8)
    Tr(0.43, 0.014, (0, 0, 0.075), m.glow(2.5), t5, seg=40)
    for i in range(18):
        a = c.uni(0, 2 * PI); r = c.uni(0.28, 0.6); z = c.uni(0.12, 1.2)
        gem_mesh(c.uni(0.014, 0.03), (r * math.cos(a), r * math.sin(a), z), m.glow(3.0), t5, stretch=1.3, rot=(c.uni(0, 3), c.uni(0, 3), 0))

looks.run("rangers", "avatar", build, NOUNS, default_seeds=range(0, 30), tags=("avatar", "explorer"))
