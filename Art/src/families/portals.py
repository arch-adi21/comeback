"""portals family: gates and portals. 10 sub-types chosen by seed % 10 (structure), seed // 10 picks a variant (0..2).
Gate is built in the XZ plane (opening faces -Y / +Y), then the root is turned for a 3/4 view."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from looks import *
import looks

NOUNS = ["Gate", "Portal", "Arch", "Threshold", "Doorway", "Passage", "Mirror", "Ring"]
KINDS = ["arch", "torii", "stargate", "trilithon", "gothic", "mirror", "floating", "vine", "tent", "lightning"]
Z0 = 0.08  # top of base slab


def seg(p0, p1, w, mat, parent, depth=0.03, y=0.0, bevel=0.004):
    """A flat bar in the XZ plane from p0 to p1 (x,z)."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    l = math.hypot(dx, dz)
    return box((l, depth, w), ((p0[0] + p1[0]) / 2, y, (p0[1] + p1[1]) / 2), mat, parent, bevel=bevel, rot=(0, -math.atan2(dz, dx), 0))


def arc_blocks(parent, cx, cz, R, a0, a1, n, depth, rad, mat, mat2=None, y=0.0):
    for i in range(n):
        a = a0 + (a1 - a0) * (i + 0.5) / n
        ln = abs(R * (a1 - a0) / n) * 1.03
        box((ln, depth, rad), (cx + R * math.cos(a), y, cz + R * math.sin(a)), mat2 if (mat2 and i % 2) else mat, parent,
            bevel=0.008, rot=(0, -(a + math.pi / 2), 0))


def squash(o, e):
    """stretch a flat-in-XZ object (rot x = pi/2) vertically by e."""
    o.scale = (1, e, 1)
    return o


def build(c):
    r = c.root("portal")
    r.rotation_euler = (0, 0, math.radians(-28))
    T = [None] + [c.tier(i) for i in range(1, 6)]
    t1, t2, t3, t4, t5 = T[1:]
    kind = c.seed % 10
    var = (c.seed // 10) % 3
    m = c.m
    # primary structure material varies: stone / stone2 / primary
    body = c.pick([m.stone2(), m.stone2(), m.secondary()]) if kind not in (1, 9) else (m.primary() if kind == 1 else m.metal())
    trim = c.pick([m.metal(), m.primary(), m.stone()])
    info = {}
    ratio = c.uni(0.8, 1.25)

    # ---------- base ----------
    def base(sw, sd, round_=False, h=Z0):
        if round_:
            cyl(sw * 0.62, h, (0, 0, h / 2), m.stone(), t1, verts=c.pick([8, 12, 24]), bevel=0.012)
            cyl(sw * 0.5, 0.02, (0, 0, h + 0.005), m.stone2(), t1, verts=24, bevel=0.004)
        else:
            box((sw, sd, h), (0, 0, h / 2), m.stone(), t1, bevel=0.015)
            box((sw * 0.92, sd * 0.85, 0.02), (0, 0, h + 0.005), m.stone2(), t1, bevel=0.005)

    # ---------- sub-types ----------
    if kind == 0:  # stone arch
        hw = c.uni(0.22, 0.32) * ratio; pw = c.uni(0.08, 0.12); ph = c.uni(0.3, 0.5); d = c.uni(0.14, 0.2)
        base(2 * (hw + pw) + 0.3, d + 0.35, var == 2)
        for s in (-1, 1):
            x = s * (hw + pw / 2)
            if var == 1: cyl(pw * 0.6, ph, (x, 0, Z0 + ph / 2), body, t1, verts=10, bevel=0.01)
            else: box((pw, d, ph), (x, 0, Z0 + ph / 2), body, t1, bevel=0.012)
            box((pw * 1.25, d * 1.15, 0.05), (x, 0, Z0 + 0.025), trim, t1, bevel=0.008)
        cz = Z0 + ph
        arc_blocks(t1, 0, cz, hw + pw / 2, 0, math.pi, 9 + var * 2, d, pw, body, m.stone())
        gem_mesh(0.05, (0, -d / 2 - 0.02, cz + hw + pw / 2 + 0.01), m.gem(), t1)
        info = dict(hw=hw, ow=hw + pw, oh=ph + hw, d=d, top=cz + hw + pw)
    elif kind == 1:  # torii
        hw = c.uni(0.26, 0.38) * ratio; pr = c.uni(0.04, 0.06); h = c.uni(0.62, 0.78); d = pr * 2.4
        base(2 * hw + 0.5, 0.4, var == 1, h=0.05)
        for s in (-1, 1):
            cyl(pr, h, (s * (hw + pr), 0, 0.05 + h / 2), m.primary(), t1, verts=14, bevel=0.005, r2=pr * 0.85)
            cyl(pr * 1.3, 0.05, (s * (hw + pr), 0, 0.075), m.stone(), t1, verts=14, bevel=0.005)
        zt = 0.05 + h
        seg((-hw - pr - 0.1, zt - 0.15), (hw + pr + 0.1, zt - 0.15), 0.045, m.primary(), t1, depth=0.045)
        box((2 * hw + 0.28, 0.1, 0.07), (0, 0, zt + 0.02), m.stone(), t1, bevel=0.01)
        for s in (-1, 1):
            seg((s * (hw + 0.14), zt + 0.045), (s * (hw + 0.27), zt + 0.1), 0.07, m.stone(), t1, depth=0.1)
        box((2 * hw + 0.1, 0.07, 0.05), (0, 0, zt - 0.05), m.primary(), t1, bevel=0.008)
        if var == 2: gem_mesh(0.045, (0, -0.06, zt - 0.1), m.gem(), t1)
        else: box((0.06, 0.04, 0.09), (0, -0.04, zt - 0.1), m.metal(), t1)
        info = dict(hw=hw, ow=hw + 2 * pr, oh=zt - 0.17 - 0.05, d=d, top=zt + 0.12)
    elif kind == 2:  # ring stargate
        R = c.uni(0.36, 0.44); rad = 0.11; d = 0.16; cz = Z0 + 0.1 + R
        base(0.7, 0.45, True)
        n = 9 + var * 3
        arc_blocks(t1, 0, cz, R, 0, 2 * math.pi, n, d, rad, body, m.stone())
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            gem_mesh(0.032, ((R) * math.cos(a), -d / 2 - 0.012, cz + R * math.sin(a)), m.gem() if i % 3 == 0 else m.glow(), t1, stretch=1.2)
        torus(R - rad / 2 - 0.01, 0.018, (0, 0, cz), m.metal(), t1, rot=(math.pi / 2, 0, 0), seg=40, minor=8)
        for s in (-1, 1): seg((s * 0.2, Z0), (s * 0.12, cz - R + 0.02), 0.07, m.stone(), t1, depth=0.12)
        info = dict(hw=R - rad / 2, ow=R + rad / 2, oh=2 * (R - rad / 2), d=d, top=cz + R + rad / 2, cz=cz, round=True)
    elif kind == 3:  # trilithon
        hw = c.uni(0.2, 0.3) * ratio; sw = c.uni(0.14, 0.2); ph = c.uni(0.45, 0.6); d = 0.2
        base(2 * (hw + sw) + 0.45, 0.6, True)
        for s in (-1, 1):
            box((sw, d, ph), (s * (hw + sw / 2), 0, Z0 + ph / 2), body, t1, bevel=0.035, rot=(0, s * 0.03, 0))
        lw = 2 * (hw + sw) + c.uni(0.04, 0.16)
        box((lw, d * 1.05, 0.15), (0, 0, Z0 + ph + 0.075), m.stone2() if body != m.stone2() else m.stone(), t1, bevel=0.035, rot=(0, c.uni(-0.04, 0.04), 0))
        for i in range(2 + var):
            a = c.uni(0.4, 2.7); rr = hw + sw + c.uni(0.14, 0.24)
            hh = c.uni(0.15, 0.3)
            box((0.09, 0.09, hh), (rr * math.cos(a) * (1 if i % 2 else -1), -abs(rr * math.sin(a)) * 0.6 - 0.1, Z0 + hh / 2), body, t1, bevel=0.025, rot=(c.uni(-.1, .1), c.uni(-.1, .1), c.uni(0, 3)))
        gem_mesh(0.045, (0, -d / 2 - 0.03, Z0 + ph + 0.075), m.gem(), t1)
        info = dict(hw=hw, ow=hw + sw, oh=ph, d=d, top=Z0 + ph + 0.15)
    elif kind == 4:  # gothic doorway
        a = c.uni(0.16, 0.24) * ratio; pw = c.uni(0.09, 0.13); ph = c.uni(0.28, 0.4); d = 0.16
        base(2 * (a + pw) + 0.3, d + 0.35)
        zs = Z0 + ph
        for s in (-1, 1):
            box((pw, d, ph), (s * (a + pw / 2), 0, Z0 + ph / 2), body, t1, bevel=0.01)
            box((pw * 1.5, d * 1.3, 0.1), (s * (a + pw * 0.3), 0, Z0 + 0.05), trim, t1, bevel=0.01)   # buttress foot
            # arc centred on the opposite springline
            arc_blocks(t1, -s * a, zs, 2 * a + pw / 2, 2 * math.pi / 3 if s < 0 else 0, math.pi if s < 0 else math.pi / 3, 5, d, pw * 0.9, body, m.stone())
            cone(pw * 0.55, 0.2, (s * (a + pw / 2), 0, zs + 0.1 + 0.02), trim, t1, verts=4, bevel=0.0, rot=(0, 0, math.pi / 4))
        tipz = zs + 1.73 * a + pw * 0.3
        cone(0.07, 0.17, (0, 0, tipz + 0.06), body, t1, verts=4, rot=(0, 0, math.pi / 4))
        gem_mesh(0.04, (0, -d / 2 - 0.02, tipz - 0.12 + var * 0.0), m.gem(), t1)
        if var:
            torus(a * 0.5, 0.015, (0, -d / 2 - 0.01, zs + a * 1.2), trim, t1, rot=(math.pi / 2, 0, 0), seg=24, minor=6)
        info = dict(hw=a, ow=a + pw, oh=ph + 1.6 * a, d=d, top=tipz + 0.15)
    elif kind == 5:  # mirror frame
        R = c.uni(0.22, 0.28); e = c.uni(1.35, 1.75) if var != 1 else 1.4; d = 0.1
        cz = Z0 + 0.12 + R * e
        base(0.65, 0.4, var == 2)
        if var == 1:  # rectangular frame
            w = R * 1.0; hh = R * e
            for s in (-1, 1):
                box((0.07, d, 2 * hh + 0.07), (s * (w + 0.035), 0, cz), m.metal(), t1, bevel=0.01)
                gem_mesh(0.04, (s * (w + 0.035), -d / 2 - 0.01, cz + hh + 0.04), m.gem(), t1, stretch=1.2)
            for s in (-1, 1): box((2 * w + 0.14, d, 0.07), (0, 0, cz + s * (hh + 0.035)), m.metal(), t1, bevel=0.01)
            hwid = w
        else:
            o = torus(R, 0.045, (0, 0, cz), m.metal(), t1, rot=(math.pi / 2, 0, 0), seg=40, minor=10); squash(o, e)
            o = torus(R - 0.05, 0.02, (0, -0.02, cz), m.primary(), t1, rot=(math.pi / 2, 0, 0), seg=40, minor=8); squash(o, e)
            hwid = R - 0.04
            for k in range(4):
                an = k * math.pi / 2 + math.pi / 4 * (var == 2)
                gem_mesh(0.04, (R * math.cos(an), -0.05, cz + R * e * math.sin(an)), m.gem(), t1, stretch=1.3)
        for s in (-1, 1): seg((s * 0.18, Z0), (s * 0.08, cz - R * e), 0.05, m.metal(), t1, depth=0.05)
        info = dict(hw=hwid, ow=R + 0.06, oh=2 * R * e - 0.06, d=d, top=cz + R * e + 0.08, cz=cz)
    elif kind == 6:  # floating ring pair
        R = c.uni(0.32, 0.4); cz = Z0 + 0.2 + R
        cyl(0.2, 0.08, (0, 0, 0.04), m.stone(), t1, verts=8, bevel=0.01)
        cyl(0.11, 0.1, (0, 0, 0.12), m.stone2(), t1, verts=8, bevel=0.01, r2=0.07)
        gem_mesh(0.045, (0, 0, 0.23), m.gem(), t1)
        torus(R, 0.055, (0, 0, cz), body, t1, rot=(math.pi / 2, 0, 0), seg=40, minor=10)
        torus(R + 0.04, 0.018, (0, 0, cz), m.metal(), t1, rot=(math.pi / 2, 0, 0), seg=40, minor=8)
        torus(R * (0.78 if var != 1 else 1.0), 0.03, (0.02, 0.12, cz + 0.02), m.primary() if var != 1 else m.metal(), t1, rot=(math.pi / 2, 0.0, 0.0) if var != 1 else (math.pi / 2, math.pi / 2.8, 0), seg=40, minor=8)
        for i in range(3 + var):
            an = i * 2.1 + 0.4
            box((0.07, 0.07, 0.05), (0.52 * math.cos(an) * 0.8, 0.52 * math.sin(an) * 0.8, 0.12 + 0.07 * i), m.stone2(), t1, bevel=0.012, rot=(c.uni(0, 1), c.uni(0, 1), c.uni(0, 1)))
        info = dict(hw=R, ow=R + 0.06, oh=2 * R, d=0.12, top=cz + R + 0.06, cz=cz, round=True)
    elif kind == 7:  # vine-wrapped arch
        hw = c.uni(0.2, 0.3) * ratio; pw = c.uni(0.09, 0.12); ph = c.uni(0.3, 0.45); d = 0.15
        base(2 * (hw + pw) + 0.3, d + 0.3)
        for s in (-1, 1):
            box((pw, d, ph + 0.02), (s * (hw + pw / 2), 0, Z0 + ph / 2), m.stone2(), t1, bevel=0.02, rot=(0, 0, s * 0.02))
        cz = Z0 + ph
        arc_blocks(t1, 0, cz, hw + pw / 2, 0, math.pi, 7, d, pw, m.stone2(), m.stone())
        Rm = hw + pw / 2
        # vine path: up the left pillar, over the arch, down the right pillar (helical)
        pts = []
        N = 34
        for i in range(N):
            t = i / (N - 1)
            if t < 0.25: x = -(hw + pw / 2); z = Z0 + (t / 0.25) * ph
            elif t < 0.75:
                an = math.pi - (t - 0.25) / 0.5 * math.pi; x = Rm * math.cos(an); z = cz + Rm * math.sin(an)
            else: x = hw + pw / 2; z = cz - ((t - 0.75) / 0.25) * ph * 0.75
            wob = math.sin(i * 1.3 + var) * 0.05
            pts.append((x + (wob if t < 0.25 or t > 0.75 else wob * 0.6), -d / 2 - 0.02 + 0.5 * (-0.03 if i % 2 else 0.03) * 1.0, z + (wob if 0.25 <= t <= 0.75 else 0)))
        for i, p in enumerate(pts):
            sphere(0.025, p, m.secondary(), t1, seg=8)
            if i % 2 == 0: sphere(0.04, (p[0] + c.uni(-.03, .03), p[1] - 0.02, p[2]), m.primary(), t1, scale=(1.3, 0.35, 0.9), seg=8)
            if i % 7 == 3: gem_mesh(0.03, (p[0], p[1] - 0.03, p[2]), m.gem(), t1, stretch=1.0)
        info = dict(hw=hw, ow=hw + pw, oh=ph + hw, d=d, top=cz + hw + pw)
    elif kind == 8:  # tent / curtain entrance
        hw = c.uni(0.22, 0.32) * ratio; h = c.uni(0.5, 0.62); d = 0.3
        base(2 * hw + 0.6, 0.55, var == 2, h=0.05)
        for s in (-1, 1):
            for yy in (-d / 2, d / 2):
                cyl(0.022, h, (s * (hw + 0.06), yy, 0.05 + h / 2), m.metal(), t1, verts=8, bevel=0.003)
        zt = 0.05 + h
        rw = hw + 0.28
        cone(rw * 1.38, 0.25, (0, 0, zt + 0.125), m.cloth(), t1, verts=4, rot=(0, 0, math.pi / 4)) if var != 1 else cone(rw * 1.1, 0.3, (0, 0, zt + 0.15), m.cloth(), t1, verts=12)
        gem_mesh(0.04, (0, 0, zt + 0.3), m.gem(), t1)
        n = 6
        for i in range(n):  # scalloped valance
            x = -rw * 0.9 + 1.8 * rw * i / (n - 1)
            cone(0.035, 0.07, (x, -rw * 0.45 * 0.7 - 0.08 if False else -d / 2 - 0.02, zt - 0.03), m.primary(), t1, verts=6, r2=0.0, rot=(math.pi, 0, 0))
        for s in (-1, 1):  # tied-back curtains
            seg((s * (hw - 0.02), zt - 0.02), (s * (hw + 0.1), 0.05 + h * 0.4), 0.14, m.cloth(), t1, depth=0.04, y=-d / 2 - 0.01)
            seg((s * (hw + 0.1), 0.05 + h * 0.4), (s * (hw + 0.2), 0.06), 0.18, m.cloth(), t1, depth=0.04, y=-d / 2 - 0.01)
            sphere(0.03, (s * (hw + 0.1), -d / 2 - 0.05, 0.05 + h * 0.4), m.metal(), t1, seg=10)
        info = dict(hw=hw, ow=hw + 0.2, oh=h * 0.95, d=d, top=zt + 0.3, vcz=0.05 + h / 2)
    else:  # lightning gate
        hw = c.uni(0.24, 0.34) * ratio; h = c.uni(0.65, 0.8); d = 0.16
        base(2 * hw + 0.55, 0.4, var == 1, h=0.06)
        tips = []
        for s in (-1, 1):
            x = s * (hw + 0.07)
            cyl(0.09, h, (x, 0, 0.06 + h / 2), m.stone2(), t1, verts=6, bevel=0.01, r2=0.045)
            for k in range(3 + var): torus(0.085 - k * 0.012, 0.014, (x, 0, 0.14 + k * h / (4 + var)), m.metal(), t1, seg=20, minor=6)
            sphere(0.055, (x, 0, 0.06 + h + 0.04), m.glow(2.5), t1, seg=12)
            tips.append((x, 0.06 + h + 0.04))
        def bolt(p0, p1, n, amp, w, mat, parent, y=0.0):
            pts = [p0]
            for i in range(1, n):
                t = i / n
                pts.append((p0[0] + (p1[0] - p0[0]) * t + c.uni(-amp, amp), p0[1] + (p1[1] - p0[1]) * t + c.uni(-amp, amp)))
            pts.append(p1)
            for a, b in zip(pts, pts[1:]): seg(a, b, w, mat, parent, depth=w, y=y, bevel=0.0)
        bolt(tips[0], tips[1], 6, 0.05, 0.02, m.glow(3.0), t1)
        info = dict(hw=hw, ow=hw + 0.16, oh=h * 0.95, d=d, top=tips[0][1] + 0.08, tips=tips, bolt=bolt, vcz=0.06 + h / 2)

    # ---------- vortex ----------
    hw, ow, oh, d, top = info["hw"], info["ow"], info["oh"], info["d"], info["top"]
    vcz = info.get("cz", info.get("vcz", Z0 + oh / 2 + 0.02))
    Rv = hw * 0.93
    ev = min(max(oh * 0.96 / 2 / Rv, 0.4), 2.4) if not info.get("round") else 1.0
    if info.get("round"): Rv = hw * 0.97
    def vdisc(R, z=vcz, y=0.0, mat=None, h=0.012):
        o = cyl(R, h, (0, y, z), mat, t1 if False else None, verts=36, bevel=0, rot=(math.pi / 2, 0, 0)); squash(o, ev); return o
    def vring(par, R, rr, y, mat):
        o = torus(R, rr, (0, y, vcz), mat, par, rot=(math.pi / 2, 0, 0), seg=36, minor=8); squash(o, ev); return o
    disc = vdisc(Rv, mat=m.glass(0.5)); disc.parent = t1
    vring(t1, Rv * 0.95, 0.014, -0.012, m.glow(2.0))
    cyl(Rv * 0.5, 0.01, (0, 0.01, vcz), m.glass(0.6), t1, verts=24, bevel=0, rot=(math.pi / 2, 0, 0)).scale = (1, ev, 1)
    sphere(0.035, (0, 0, vcz), m.glow(3.0), t1, seg=10)
    if kind == 9:
        info["bolt"](info["tips"][0], (0, vcz + oh * 0.2), 4, 0.03, 0.016, m.glow(3), t1)

    # ---------- tier 2: rings, lamps, steps ----------
    for i, f in enumerate((0.72, 0.52, 0.34)):
        vring(t2, Rv * f, 0.012 + 0.003 * i, (-0.02, 0.02, -0.03)[i], m.glow(2.0 + i * 0.5) if i % 2 == 0 else m.gem(1.6, 0.8))
    for s in (-1, 1):
        x = s * (ow + 0.13)
        if kind == 6: x = s * (ow + 0.28)
        cyl(0.035, 0.2, (x, -0.04, Z0 + 0.1), m.stone2(), t2, verts=8, bevel=0.005, r2=0.025)
        cone(0.06, 0.05, (x, -0.04, Z0 + 0.22), m.metal(), t2, verts=10, r2=0.04)
        sphere(0.04, (x, -0.04, Z0 + 0.27), m.glow(2.5), t2, seg=10)
    sdp = d / 2 + 0.28 + (0.1 if kind in (2, 3, 8) else 0)
    box((2 * hw + 0.1, 0.14, 0.04), (0, -sdp - 0.04, 0.02), m.stone(), t2, bevel=0.01)
    box((2 * hw - 0.05, 0.12, 0.03), (0, -sdp - 0.17, 0.015), m.stone2(), t2, bevel=0.008)

    # ---------- tier 3: obelisks, runes, spiral ----------
    for s in (-1, 1):
        x = s * (ow + 0.32 + (0.05 if kind in (3, 8) else 0))
        oh2 = 0.5 + 0.06 * var
        cyl(0.075, oh2, (x, 0.02, Z0 + oh2 / 2), m.stone2(), t3, verts=4, bevel=0.008, r2=0.045, rot=(0, 0, math.pi / 4))
        cone(0.047, 0.1, (x, 0.02, Z0 + oh2 + 0.05), m.metal(), t3, verts=4, rot=(0, 0, math.pi / 4))
        gem_mesh(0.035, (x, -0.06, Z0 + oh2 * 0.6), m.glow(2.5), t3, stretch=1.4)
        rune(c.seed * 3 + (1 if s > 0 else 2), 0.05, (x, -0.057, Z0 + oh2 * 0.3), m.glow(2.2), t3, rot=(math.pi / 2, 0, 0))
        rune(c.seed * 5 + (3 if s > 0 else 4), 0.04, (s * (ow - 0.02) * (0.9 if kind not in (1, 6, 2) else 0.0) if kind not in (1, 2, 6) else x, -d / 2 - 0.02 if kind not in (1, 2, 6) else -0.057, Z0 + 0.17 if kind not in (1, 2, 6) else Z0 + oh2 * 0.45), m.glow(2.0), t3, rot=(math.pi / 2, 0, 0))
    for i in range(7):
        rune(c.seed * 11 + i, 0.032, ((i - 3) * 0.1 * min(1.0, ow * 1.5), -sdp - 0.04, 0.045), m.glow(1.8), t3, rot=(0, 0, 0))
    for i in range(12):
        t = i / 11; ang = t * 3 * math.pi * 2 / 2 + 0.5
        rr = Rv * (0.9 - 0.7 * t)
        gem_mesh(0.022 + 0.01 * (1 - t), (rr * math.cos(ang), 0.03, vcz + rr * ev * math.sin(ang)), m.gem(1.8), t3, stretch=1.2)

    # ---------- tier 4: orbiting gems, floating steps, banners ----------
    rx, ry = ow + 0.22, d / 2 + 0.28
    for i in range(9):
        th = 2 * math.pi * i / 9
        gem_mesh(0.04 + 0.01 * (i % 2), (rx * math.cos(th), ry * math.sin(th), top * 0.55 + 0.12 * math.sin(2 * th + 1) + 0.12), m.gem(2.0), t4, stretch=1.5)
    torus(rx, 0.006, (0, 0, top * 0.55 + 0.12), m.glow(1.5), t4, seg=48, minor=6)
    for i in range(4):
        box((0.3 - 0.03 * i, 0.16, 0.035), (0.03 * (i % 2), -sdp - 0.22 - 0.05 * i, 0.16 + 0.07 * i), m.stone2(), t4, bevel=0.01, rot=(0, 0, 0.05 * (i - 1)))
        gem_mesh(0.016, (0.03 * (i % 2), -sdp - 0.22 - 0.05 * i, 0.12 + 0.07 * i), m.glow(2), t4)
    for s in (-1, 1):
        x = s * (ow + 0.32 + (0.05 if kind in (3, 8) else 0)) + s * 0.14
        cyl(0.012, 0.65, (x, 0.02, Z0 + 0.32), m.metal(), t4, verts=6, bevel=0)
        box((0.12, 0.01, 0.34), (x - s * 0.06, 0.02, Z0 + 0.43), m.cloth(), t4, bevel=0.002)
        cone(0.06, 0.08, (x - s * 0.06, 0.02, Z0 + 0.22), m.primary(), t4, verts=3, rot=(math.pi, 0, math.pi / 2 * 0))
        sphere(0.025, (x, 0.02, Z0 + 0.67), m.glow(2.5), t4, seg=8)

    # ---------- tier 5: crown, wings, halo ----------
    cx5 = info.get("cz", 0) if False else 0
    tz = top + 0.02
    for i in range(7):
        an = (i - 3) * 0.33
        hh = 0.2 - abs(i - 3) * 0.035
        cone(0.028, hh, (math.sin(an) * 0.17, 0, tz + 0.08 + math.cos(an) * 0.02 + hh / 2 - abs(i - 3) * 0.01), m.metal(), t5, verts=5, rot=(0, an, 0))
        gem_mesh(0.022, (math.sin(an) * (0.17 + hh * 0.5 * math.sin(an)), 0, tz + 0.08 + hh + 0.01), m.gem(2.4), t5, stretch=1.3)
    cyl(0.2, 0.05, (0, 0, tz + 0.03), m.metal(), t5, verts=20, bevel=0.006, r2=0.15)
    gem_mesh(0.08, (0, 0, tz + 0.37), m.gem(3.5), t5, stretch=1.7)
    for s in (-1, 1):
        for k in range(6):
            a = math.radians(15 + k * 13)
            L = 0.36 - k * 0.035
            p0 = (s * (ow + 0.02), top * 0.52 + k * 0.012)
            p1 = (p0[0] + s * L * math.cos(a), p0[1] + L * math.sin(a))
            seg(p0, p1, 0.07, m.glass(0.55), t5, depth=0.01, y=0.1, bevel=0.0)
            seg(p0, p1, 0.015, m.glow(2.5), t5, depth=0.012, y=0.1, bevel=0.0)
    torus(ow + 0.2, 0.012, (0, 0.22, top * 0.55), m.glow(2.6), t5, rot=(math.pi / 2, 0, 0), seg=48, minor=8)
    torus(ow + 0.27, 0.006, (0, 0.22, top * 0.55), m.gem(1.8, 0.7), t5, rot=(math.pi / 2, 0, 0), seg=48, minor=6)
    torus(ow + 0.3, 0.012, (0, 0, 0.012), m.glow(2.2), t5, seg=48, minor=6)
    vring(t5, Rv * 0.2, 0.01, 0.02, m.glow(3.5))
    for i in range(5):
        an = 2.4 * i + 0.6
        gem_mesh(0.03, (0.14 * math.cos(an) * (1 + i * 0.1), -0.1 * math.sin(an), tz + 0.55 + 0.04 * i), m.gem(2.5), t5, stretch=1.4)

    # tuck everything under the right tiers if some pieces were left unparented
    for o in bpy.data.objects:
        if o.parent is None and o.type == 'MESH': o.parent = t1


looks.run("portals", "world", build, NOUNS, default_seeds=range(0, 30), tags=("portal", "gate"))
