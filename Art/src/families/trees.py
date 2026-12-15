"""Family: trees / living plants. 10 sub-types chosen by seed % 10, variant by seed // 10 (3 variants each).
0 arcane gem-leaf tree, 1 giant flower, 2 mushroom cluster, 3 bonsai, 4 coral tree, 5 willow, 6 pine,
7 cactus/succulent garden, 8 hanging vines, 9 lotus pond."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from looks import *
import looks
import bmesh, bpy
from mathutils import Vector

# ---------------------------------------------------------------- geometry helpers
def _mk(bm, loc, mat, parent, smooth=True, name="part"):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if mat: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = smooth
    if parent: o.parent = parent
    return o

def tube(pts, rad, mat, parent, sides=6, name="tube"):
    """Tapered tube along a polyline; rad is a list (one per point)."""
    bm = bmesh.new(); rings = []; ref = None; n = len(pts)
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if ref is None: ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        n1 = ref - t * ref.dot(t)
        if n1.length < 1e-5: n1 = Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 1, 0))
        n1.normalize(); ref = n1; n2 = t.cross(n1)
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            ring.append(bm.verts.new(p + (n1 * math.cos(a) + n2 * math.sin(a)) * rad[i]))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    bm.faces.new(rings[-1]); bm.faces.new(rings[0][::-1])
    return _mk(bm, (0, 0, 0), mat, parent, True, name)

def lathe(prof, loc, mat, parent, seg=12, smooth=True, name="lathe"):
    """Solid of revolution from [(radius, z), ...]; radius 0 gives a single apex vertex."""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        if r < 1e-6: rings.append([bm.verts.new((0, 0, z))])
        else: rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(seg):
            k2 = (k + 1) % seg
            if len(a) == 1: bm.faces.new((a[0], b[k2], b[k]))
            elif len(b) == 1: bm.faces.new((a[k], a[k2], b[0]))
            else: bm.faces.new((a[k], a[k2], b[k2], b[k]))
    if len(rings[-1]) > 1: bm.faces.new(rings[-1])
    if len(rings[0]) > 1: bm.faces.new(rings[0][::-1])
    return _mk(bm, loc, mat, parent, smooth, name)

def aim(o, d, roll=0.0):
    o.rotation_euler = Vector(d).normalized().to_track_quat('Z', 'Y').to_euler()
    if roll: o.rotation_euler.rotate_axis('Z', roll)
    return o

def leaf(loc, d, size, mat, parent, scale=(0.5, 0.18, 1.0), roll=0.0, seg=8):
    o = sphere(size, (0, 0, 0), mat, parent, scale=scale, seg=seg)
    aim(o, d, roll); o.location = loc
    return o

def gleaf(loc, d, size, mat, parent, roll=0.0, flat=0.4):
    o = gem_mesh(size, (0, 0, 0), mat, parent, stretch=2.0)
    o.scale = (1, flat, 1)
    aim(o, d, roll); o.location = loc
    return o

def V(*a): return Vector(a)

def ring_dir(a, tilt): return V(math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt), math.sin(tilt))

# ---------------------------------------------------------------- shared decorations
def base(c, t, R, kind="grass"):
    if kind == "pot":
        lathe([(R * 0.7, 0), (R * 0.85, 0.01), (R, 0.1), (R * 1.05, 0.12), (R * 1.05, 0.14), (R * 0.92, 0.14), (R * 0.92, 0.09), (0, 0.09)], (0, 0, 0), c.m.stone2(), t, seg=14, name="pot")
        torus(R * 1.0, 0.012, (0, 0, 0.125), c.m.metal(), t, seg=24, minor=6)
        return 0.09
    if kind == "rock":
        for i in range(5):
            a = i * 1.3 + c.uni(0, 1)
            sphere(R * c.uni(0.25, 0.4), (math.cos(a) * R * 0.55, math.sin(a) * R * 0.55, 0.03), c.m.stone(), t, scale=(1, 1, 0.5), seg=8)
        sphere(R * 0.8, (0, 0, 0.0), c.m.stone2(), t, scale=(1, 1, 0.14), seg=12)
        return 0.06
    lathe([(R, 0), (R * 1.02, 0.04), (R * 0.97, 0.07), (0, 0.08)], (0, 0, 0), c.m.stone2(), t, seg=12, name="base")
    lathe([(R * 0.98, 0.065), (R * 0.9, 0.085), (0, 0.09)], (0, 0, 0), c.m.primary(), t, seg=12, name="moss")
    return 0.085

def fireflies(c, t, R, z0, z1, n, size=0.015):
    for i in range(n):
        a = c.uni(0, 6.28); r = R * math.sqrt(c.uni(0.05, 1))
        sphere(size * c.uni(0.8, 1.4), (math.cos(a) * r, math.sin(a) * r, c.uni(z0, z1)), c.m.glow(2.0), t, seg=6)

def halo(c, t, R, z, tilt=0.0, r=0.012):
    torus(R, r, (0, 0, z), c.m.glow(2.0), t, rot=(tilt, 0, 0), seg=48, minor=6)

def crown(c, t, z, size=0.12):
    gem_mesh(size, (0, 0, z), c.m.gem(2.4), t, stretch=1.8)

def ground_glow(c, t, R, z=0.02):
    torus(R, 0.012, (0, 0, z), c.m.glow(1.8), t, seg=48, minor=6)

def roots(c, t, R, n, mat, h=0.1):
    for i in range(n):
        a = i * 6.28 / n + c.uni(-0.3, 0.3)
        pts = [V(math.cos(a) * R * 0.2, math.sin(a) * R * 0.2, h), V(math.cos(a) * R * 0.5, math.sin(a) * R * 0.5, h * 0.6 + 0.03),
               V(math.cos(a + 0.2) * R * 0.85, math.sin(a + 0.2) * R * 0.85, 0.025)]
        tube(pts, [0.04, 0.028, 0.012], mat, t, sides=5)

# ---------------------------------------------------------------- generic branching tree
def branch(c, p0, d, L, r0, steps=5, curl=0.25, droop=0.0):
    pts = [p0]; p = p0; d = Vector(d).normalized()
    for i in range(steps):
        d = (d + V(c.uni(-1, 1), c.uni(-1, 1), c.uni(-0.6, 0.6)) * curl + V(0, 0, -droop * 0.35)).normalized()
        p = p + d * L / steps; pts.append(p)
    rad = [r0 * (1 - 0.75 * i / steps) for i in range(steps + 1)]
    return pts, rad, d

def tree(c, T, P):
    bark = P.get("bark") or c.m.secondary()
    top = base(c, T[1], P["R"], P["base"])
    h = P["h"]; n = 9; ph = c.uni(0, 6.28); pts = []; rad = []
    for i in range(n + 1):
        f = i / n; w = P["twist"] * f
        pts.append(V(math.cos(f * P["turns"] + ph) * w + P.get("lean", 0) * f * f, math.sin(f * P["turns"] + ph) * w, top - 0.02 + f * h))
        rad.append(P["r"] * (1.35 - 1.0 * f) if f < 0.15 else P["r"] * (1.15 - 0.85 * f))
    tube(pts, rad, bark, T[1], sides=7, name="trunk")
    tips = []; n1, n2 = P["nb"]
    def grow(tier, p0, d, L, r0, depth):
        bp, br, dd = branch(c, p0, d, L, r0, curl=P.get("curl", 0.25), droop=P.get("droop", 0.0))
        tube(bp, br, bark, T[tier], sides=5, name="branch")
        if depth < P.get("fork", 0):
            for k in range(2):
                pp = bp[c.rng.randint(3, 5)]
                grow(tier, pp, dd + V(c.uni(-.8, .8), c.uni(-.8, .8), c.uni(0, .8)), L * 0.6, r0 * 0.5, depth + 1)
        else:
            tips.append((tier, bp[-1], dd))
            decorate(tier, bp[-1], dd, bp)
    def decorate(tier, tip, d, bp):
        t = T[tier]; k = P["kind"]
        if k in ("leaf", "gem"):
            for j in range(P["ln"]):
                dd = (d + V(c.uni(-1, 1), c.uni(-1, 1), c.uni(-.3, 1))).normalized()
                loc = tip if j < P["ln"] - 1 else bp[3]
                if k == "gem" and j % 3 == 0: gleaf(loc + dd * 0.04, dd, P["ls"], c.m.gem(0.9), t, c.uni(0, 6))
                elif k == "gem": gleaf(loc + dd * 0.04, dd, P["ls"], c.m.primary(), t, c.uni(0, 6))
                else: leaf(loc + dd * 0.04, dd, P["ls"], c.m.primary(), t, roll=c.uni(0, 6))
        elif k == "pad":
            for j in range(3):
                sphere(P["ls"] * c.uni(0.7, 1.0), tip + V(c.uni(-.4, .4), c.uni(-.4, .4), c.uni(0, .25)) * P["ls"], c.m.primary(), t, scale=(1, 1, 0.55), seg=10)
        elif k == "coral":
            sphere(0.032, tip, c.m.glow(0.9), t, seg=8)
        elif k == "strand":
            sphere(P["ls"] * 0.45, tip, c.m.primary(), t, scale=(1, 1, 0.6), seg=8)
            for j in range(P["strands"]):
                a = c.uni(0, 6.28); L = c.uni(0.28, 0.42) if tier < 3 else 0.4
                sp = tip + V(math.cos(a), math.sin(a), 0) * 0.025; pp = [sp]
                for s in range(1, 5): pp.append(sp + V(math.cos(a) * 0.05 * s * 0.4, math.sin(a) * 0.05 * s * 0.4, -L * s / 4))
                pp = [Vector((q.x, q.y, max(q.z, top + 0.06))) for q in pp]
                tube(pp, [0.008, 0.007, 0.006, 0.005, 0.003], bark, t, sides=4)
                for s in range(1, 5):
                    leaf(pp[s], V(c.uni(-.5, .5), c.uni(-.5, .5), -1), 0.05, c.m.primary(), t, scale=(0.45, 0.2, 1), roll=c.uni(0, 6), seg=6)
    for i in range(n1 + n2):
        tier = 1 if i < n1 else 2
        f = c.uni(0.55, 0.95) if i >= 1 else 0.98
        p0 = pts[min(n, int(f * n))]; a = i * 2.4 + c.uni(-.4, .4)
        sp = P["spread"]
        d = V(math.cos(a) * sp, math.sin(a) * sp, c.uni(.5, 1.1) * P["up"])
        grow(tier, p0, d, P["blen"] * c.uni(0.85, 1.15), P["r"] * 0.5, 0)
    # tier 3: fruit + roots
    rs = P.get("fruit_r", 0.035)
    for i in range(P.get("nfruit", 8)):
        tr, tip, d = tips[(i * 3 + 1) % len(tips)]
        o = V(c.uni(-.06, .06), c.uni(-.06, .06), -0.05 - 0.02 * (i % 3))
        mt = c.m.gem(1.4) if i % 2 == 0 else c.m.glow(1.6)
        sphere(rs, tip + o, mt, T[3], seg=8)
    roots(c, T[3], P["R"], 6, bark, h=top + 0.04)
    # tier 4: fireflies + ground glow
    zmax = max(t[1].z for t in tips)
    fireflies(c, T[4], P["R"] * 1.3, 0.2, zmax + 0.1, 16)
    ground_glow(c, T[4], P["R"] * 1.05, top)
    # tier 5: crown + halo + runes
    crown(c, T[5], zmax + 0.2)
    halo(c, T[5], P["R"] * 1.25, zmax + 0.2, 0.0)
    halo(c, T[5], P["R"] * 0.7, zmax + 0.2, 1.2, 0.009)
    rune_ring(P["R"] * 1.15, 10, 0.04, top, c.m.glow(2.0), T[5])
    fireflies(c, T[5], P["R"] * 1.5, 0.1, zmax + 0.25, 14, 0.02)

def make_tree(c, T, v, kind):
    if kind == "gem":
        P = dict(R=0.4, base="grass", h=[0.55, 0.5, 0.6][v], r=0.055, twist=[0.05, 0.09, 0.02][v], turns=[6, 9, 3][v], nb=[(3, 3), (4, 3), (3, 4)][v],
                 spread=[0.8, 1.0, 0.55][v], up=1, blen=[0.28, 0.3, 0.32][v], kind="gem" if v != 1 else "leaf", ln=8, ls=[0.075, 0.07, 0.09][v], fork=[0, 1, 0][v])
    elif kind == "bonsai":
        P = dict(R=0.3, base="pot", h=[0.3, 0.34, 0.26][v], r=0.07, twist=[0.1, 0.14, 0.06][v], turns=[4, 3, 5][v], lean=[0.1, -0.14, 0.05][v], nb=[(2, 2), (2, 3), (3, 2)][v],
                 spread=1.4, up=0.5, blen=[0.2, 0.22, 0.17][v], kind="pad", ls=[0.1, 0.12, 0.09][v], curl=0.3, nfruit=6, fruit_r=0.03)
    elif kind == "coral":
        P = dict(R=0.38, base="rock", h=[0.3, 0.22, 0.35][v], r=0.05, twist=0.03, turns=3, nb=[(3, 3), (4, 3), (3, 4)][v], spread=[0.8, 1.2, 0.6][v], up=1.0,
                 blen=[0.28, 0.24, 0.3][v], kind="coral", fork=[1, 2, 1][v], curl=0.5, bark=c.m.primary(), nfruit=8, fruit_r=0.03)
    else:  # willow
        P = dict(R=0.42, base="grass", h=[0.45, 0.5, 0.4][v], r=0.07, twist=[0.04, 0.08, 0.02][v], turns=4, nb=[(4, 3), (4, 4), (3, 3)][v], spread=0.55, up=1.3,
                 blen=[0.26, 0.22, 0.3][v], kind="strand", ls=0.09, strands=[3, 4, 3][v], droop=0.4, curl=0.15, nfruit=7, fruit_r=0.03)
    tree(c, T, P)

# ---------------------------------------------------------------- sub-types
def flower(c, T, v):
    base(c, T[1], 0.4)
    h = [0.62, 0.55, 0.7][v]; lean = c.uni(-0.1, 0.1)
    pts = [V(lean * (i / 6) ** 2, 0.02 * math.sin(i), 0.08 + h * i / 6) for i in range(7)]
    tube(pts, [0.04] + [0.03] * 5 + [0.035], c.m.secondary(), T[1], sides=6, name="stem")
    cen = pts[-1] + V(0, 0, 0.02)
    for s in (1, -1):
        a = 1.57 + s * 1.57
        lp = [V(0, 0, 0.12 + 0.08 * k) for k in range(2)]
        leaf(V(s * 0.12, 0, 0.22), V(s * 1.0, 0, 0.7), 0.15, c.m.primary(), T[1], scale=(0.4, 0.12, 1.0), roll=1.57, seg=10)
    nt = [10, 8, 12][v]; sz = [0.17, 0.2, 0.15][v]
    shape = [(0.38, 0.12, 1.0), (0.5, 0.1, 1.0), (0.3, 0.1, 1.2)][v]
    for i in range(nt):
        a = 6.28 * i / nt; d = ring_dir(a, 0.75)
        leaf(cen + d * sz * 0.9, d, sz, c.m.primary(), T[1], scale=shape, roll=a, seg=10)
    sphere(0.07, cen + V(0, 0, 0.02), c.m.secondary(), T[1], scale=(1, 1, 0.6), seg=10)
    sphere(0.045, cen + V(0, 0, 0.05), c.m.glow(1.5), T[1], seg=8)
    # t2 outer ring + side leaf
    nt2 = nt + 2
    for i in range(nt2):
        a = 6.28 * (i + 0.5) / nt2; d = ring_dir(a, 0.3)
        leaf(cen + d * sz * 1.25 + V(0, 0, -0.02), d, sz * 1.15, c.m.primary(), T[2], scale=shape, roll=a, seg=10)
    for s in (1, -1):
        leaf(V(s * 0.16, 0.05, 0.4), V(s, 0, 0.5), 0.17, c.m.primary(), T[2], scale=(0.4, 0.12, 1.0), roll=1.57, seg=10)
    # t3 pollen + buds
    for i in range(14):
        a = i * 2.4; r = 0.045 * math.sqrt(i / 14 + 0.1) * 2
        sphere(0.013, cen + V(math.cos(a) * r, math.sin(a) * r, 0.085), c.m.gem(1.8), T[3], seg=6)
    for s in (1, -1):
        bp = [V(s * 0.12 * (k / 4), 0, 0.15 + 0.22 * k / 4 + 0.05 * math.sin(k)) for k in range(5)]
        bp = [V(0, 0, 0.18) + V(s * 0.17 * (k / 4) ** 1.3, 0, 0.2 * k / 4) for k in range(5)]
        tube(bp, [0.018, 0.016, 0.014, 0.013, 0.012], c.m.secondary(), T[3], sides=5)
        bud = bp[-1] + V(0, 0, 0.04)
        sphere(0.05, bud, c.m.primary(), T[3], scale=(0.8, 0.8, 1.2), seg=8); sphere(0.02, bud + V(0, 0, 0.05), c.m.glow(1.5), T[3], seg=6)
    # t4 fireflies + roots + ring
    fireflies(c, T[4], 0.45, 0.15, h + 0.35, 14); ground_glow(c, T[4], 0.42, 0.09); roots(c, T[4], 0.4, 5, c.m.secondary(), h=0.12)
    # t5
    crown(c, T[5], cen.z + 0.3, 0.1); halo(c, T[5], 0.28, cen.z + 0.12, 0.2); halo(c, T[5], 0.5, 0.09, 0.0)
    rune_ring(0.36, 10, 0.04, 0.09, c.m.glow(2.0), T[5]); fireflies(c, T[5], 0.5, 0.1, h + 0.4, 12, 0.02)
    for i in range(5):
        a = i * 1.256 + 0.3; d = ring_dir(a, 1.1)
        gleaf(cen + d * 0.2 + V(0, 0, 0.12), d, 0.07, c.m.gem(1.5), T[5], a)

def dome(c, loc, r, hgt, t, mat, seg=12):
    prof = [(0, hgt)] + [(r * math.sin(a), hgt * math.cos(a)) for a in [0.35, 0.7, 1.05, 1.35]] + [(r * 1.02, 0.0), (r * 0.9, -0.012), (0, -0.012)]
    return lathe(prof, loc, mat, t, seg=seg, name="cap")

def mushroom(c, T, tier, loc, h, r, spots=True, tilt=V(0, 0, 0), stalk=None, capm=None):
    t = T[tier]; capm = capm or c.m.primary(); stalk = stalk or c.m.secondary()
    pts = [V(loc.x + tilt.x * (k / 3) ** 2, loc.y + tilt.y * (k / 3) ** 2, loc.z + h * k / 3) for k in range(4)]
    tube(pts, [r * 0.34, r * 0.24, r * 0.2, r * 0.22], stalk, t, sides=8, name="stalk")
    cp = pts[-1] - V(0, 0, 0.01)
    o = dome(c, cp, r, r * 0.75, t, capm, seg=12)
    if spots:
        for i in range(5):
            a = i * 2.4 + c.uni(0, 1); rr = r * c.uni(0.35, 0.75)
            z = r * 0.75 * math.cos(math.asin(min(0.95, rr / r))) + 0.004
            sphere(r * 0.12, cp + V(math.cos(a) * rr, math.sin(a) * rr, z), c.m.stone2() if False else c.m.metal(), t, scale=(1, 1, 0.4), seg=6)

def mushrooms(c, T, v):
    base(c, T[1], 0.42)
    big = [0.55, 0.45, 0.6][v]
    mushroom(c, T, 1, V(0, 0, 0.07), big, 0.27, tilt=V(c.uni(-.05, .05), 0.03, 0))
    mushroom(c, T, 1, V(0.25, -0.1, 0.07), big * 0.5, 0.16)
    mushroom(c, T, 1, V(-0.2, 0.15, 0.07), big * 0.38, 0.13)
    # moss tufts
    for i in range(4):
        a = i * 1.6 + 0.4; sphere(0.04, V(math.cos(a) * 0.3, math.sin(a) * 0.3, 0.08), c.m.primary(), T[1], scale=(1, 1, 0.6), seg=8)
    # t2: more mushrooms
    for i in range(5):
        a = i * 1.25 + 2.2; rr = c.uni(0.25, 0.36)
        mushroom(c, T, 2, V(math.cos(a) * rr, math.sin(a) * rr, 0.07), c.uni(0.1, 0.2), c.uni(0.07, 0.11), tilt=V(c.uni(-.04, .04), c.uni(-.04, .04), 0))
    # t3: glowing gem spots and glow gills ring
    cz = 0.07 + big
    for i in range(6):
        a = i * 1.05; sphere(0.035, V(math.cos(a) * 0.15, math.sin(a) * 0.15, cz + 0.17 + 0.06 * math.sin(a * 2)), c.m.gem(1.6), T[3], scale=(1, 1, 0.5), seg=6)
    torus(0.275, 0.014, V(0, 0, cz + 0.0), c.m.glow(1.6), T[3], seg=32, minor=6)
    # t4: fireflies, fairy ring of small glowing mushrooms, small tall one
    for i in range(8):
        a = i * 0.785 + 0.2
        mushroom(c, T, 4, V(math.cos(a) * 0.46, math.sin(a) * 0.46, 0.05), 0.07, 0.04, spots=False, capm=c.m.glow(1.5))
    fireflies(c, T[4], 0.5, 0.2, big + 0.4, 16)
    # t5: crown gem above cap + halo + runes
    crown(c, T[5], cz + 0.38, 0.1); halo(c, T[5], 0.22, cz + 0.22, 0.0); ground_glow(c, T[5], 0.48, 0.09)
    rune_ring(0.4, 10, 0.04, 0.09, c.m.glow(2.0), T[5]); fireflies(c, T[5], 0.55, 0.1, big + 0.5, 12, 0.02)
    for i in range(5):
        a = i * 1.256; gem_mesh(0.04, V(math.cos(a) * 0.15, math.sin(a) * 0.15, cz + 0.12), c.m.gem(1.5), T[5])

def pine(c, T, v):
    top = base(c, T[1], 0.4)
    tube([V(0, 0, top), V(0, 0, top + 0.18)], [0.055, 0.045], c.m.secondary(), T[1], sides=7, name="trunk")
    seg = [7, 8, 6][v]; tiers = [4, 5, 4][v]; hl = [0.17, 0.15, 0.2][v]
    z = top + 0.1; R0 = [0.3, 0.27, 0.32][v]
    layers = []
    for i in range(tiers):
        R = R0 * (1 - i / (tiers + 0.7)); lathe([(0, z + hl * 1.2), (R, z), (R * 0.55, z - 0.025), (0, z - 0.025)], V(0, 0, 0), c.m.primary(), T[1], seg=seg, name="layer")
        layers.append((z, R)); z += hl * 0.72
    if v == 2:
        pass
    ztop = z + hl * 0.5
    sphere(0.035, V(0, 0, ztop + 0.04), c.m.gem(1.2), T[1], seg=8)
    # t2: extra skirt layers underneath, snow-like tips: bigger lower skirt + more tiers above? add inner ring of leaf-cones
    for i, (zz, R) in enumerate(layers[:3]):
        for k in range(8):
            a = k * 0.785 + i
            cone(0.035, 0.12, V(math.cos(a) * R * 0.9, math.sin(a) * R * 0.9, zz - 0.04), c.m.primary(), T[2], verts=5, r2=0.0, rot=(0.0, 0.0, 0)) if False else None
    lathe([(0, layers[0][0] - 0.08), (R0 * 1.25, layers[0][0] - 0.04), (R0 * 0.7, layers[0][0] - 0.07), (0, layers[0][0] - 0.07)], V(0, 0, 0), c.m.primary(), T[2], seg=seg + 2, name="skirt")
    for i, (zz, R) in enumerate(layers):
        for k in range(3):
            a = k * 2.1 + i * 0.9
            cone(0.04, 0.1, V(math.cos(a) * R * 0.95, math.sin(a) * R * 0.95, zz + 0.0), c.m.primary(), T[2], verts=6, r2=0.0, rot=(math.cos(a) * 0.9 * -1 if False else 0, 0, 0))
    # t3: ornaments + garland
    for i, (zz, R) in enumerate(layers):
        for k in range(3):
            a = k * 2.1 + i * 1.3 + 0.5
            sphere(0.032, V(math.cos(a) * R * 0.75, math.sin(a) * R * 0.75, zz + 0.01), c.m.gem(1.5) if (i + k) % 2 else c.m.glow(1.5), T[3], seg=8)
    pts = [V(math.cos(a) * (0.27 - 0.045 * (a / 6.28)), math.sin(a) * (0.27 - 0.045 * (a / 6.28)), top + 0.12 + 0.5 * a / 12.5) for a in [i * 0.8 for i in range(14)]]
    # t4: roots, fireflies, ground ring
    roots(c, T[4], 0.4, 6, c.m.secondary(), h=top + 0.05); fireflies(c, T[4], 0.45, 0.15, ztop, 16); ground_glow(c, T[4], 0.42, top)
    # t5: star crown
    crown(c, T[5], ztop + 0.16, 0.1); halo(c, T[5], 0.42, ztop - 0.35, 0.0); halo(c, T[5], 0.3, ztop - 0.1, 0.0, 0.009)
    rune_ring(0.36, 10, 0.04, top, c.m.glow(2.0), T[5]); fireflies(c, T[5], 0.5, 0.1, ztop + 0.1, 12, 0.02)

def cactus(c, T, v):
    top = base(c, T[1], 0.45, "pot" if v == 1 else "grass")
    h = [0.58, 0.5, 0.65][v]
    def column(tier, x, y, hh, rr, arms=0, verts=8):
        t = T[tier]
        lathe([(rr * 0.9, top), (rr, top + 0.03), (rr, top + hh - rr), (rr * 0.7, top + hh - rr * 0.1), (0, top + hh), ], V(x, y, 0), c.m.primary(), t, seg=verts, name="cactus")
        for k in range(verts):  # ribs
            a = 6.28 * k / verts
            tube([V(x + math.cos(a) * rr * 1.0, y + math.sin(a) * rr * 1.0, top + 0.05), V(x + math.cos(a) * rr * 1.02, y + math.sin(a) * rr * 1.02, top + hh - rr * 0.6)], [0.008, 0.008], c.m.secondary(), t, sides=4) if False else None
    column(1, 0, 0, h, 0.12, verts=9)
    column(1, 0.26, -0.08, h * 0.38, 0.07)
    column(1, -0.22, 0.12, h * 0.28, 0.065)
    # spines: tiny metal dots
    for i in range(10):
        a = i * 2.4; z = top + 0.1 + (i / 10) * (h - 0.2)
        cone(0.012, 0.04, V(math.cos(a) * 0.125, math.sin(a) * 0.125, z), c.m.metal(), T[1], verts=4, rot=(0, 1.57, a)) if False else None
        sphere(0.012, V(math.cos(a) * 0.123, math.sin(a) * 0.123, z), c.m.metal(), T[1], seg=5)
    for i in range(3):
        a = i * 2.1; sphere(0.035, V(0.26 + math.cos(a) * 0.05, -0.08 + math.sin(a) * 0.05, top + h * 0.2), c.m.secondary(), T[1], seg=6) if False else None
    # t2: arms and rosette succulents
    for s in (1, -1):
        zz = top + h * (0.4 if s > 0 else 0.55)
        pts = [V(s * 0.1, 0, zz), V(s * 0.2, 0, zz + 0.01), V(s * 0.25, 0, zz + 0.1), V(s * 0.25, 0, zz + 0.2)]
        tube(pts, [0.05, 0.05, 0.05, 0.045], c.m.primary(), T[2], sides=8, name="arm")
        sphere(0.047, pts[-1] + V(0, 0, 0.0), c.m.primary(), T[2], seg=8)
    for i, (x, y) in enumerate([(-0.28, -0.22), (0.12, 0.3), (0.34, 0.2)]):
        for k in range(8):
            a = k * 0.785
            leaf(V(x + math.cos(a) * 0.04, y + math.sin(a) * 0.04, top + 0.05), ring_dir(a, 0.8), 0.07, c.m.primary(), T[2], scale=(0.5, 0.2, 1.0), roll=a, seg=6)
        sphere(0.02, V(x, y, top + 0.07), c.m.secondary(), T[2], seg=6)
    # t3: flowers
    fl = [V(0, 0, top + h + 0.02), V(0.26, -0.08, top + h * 0.38 + 0.02), V(0.25, 0, top + h * 0.4 + 0.24), V(-0.25, 0, top + h * 0.55 + 0.24), V(-0.22, 0.12, top + h * 0.28 + 0.02)]
    for p in fl:
        for k in range(6):
            a = k * 1.05; d = ring_dir(a, 0.6)
            leaf(p + d * 0.04, d, 0.06, c.m.glow(1.4), T[3], scale=(0.4, 0.12, 1.0), roll=a, seg=6)
        sphere(0.022, p + V(0, 0, 0.02), c.m.gem(1.5), T[3], seg=6)
    # t4: tall second cactus, extra rosettes, fireflies
    column(4, -0.3, -0.2, h * 0.7, 0.08, verts=8)
    for i, (x, y) in enumerate([(0.3, -0.3), (-0.1, -0.38), (-0.42, 0.0)]):
        for k in range(10):
            a = k * 0.628
            leaf(V(x + math.cos(a) * 0.04, y + math.sin(a) * 0.04, top + 0.05), ring_dir(a, 0.9), 0.08, c.m.secondary(), T[4], scale=(0.5, 0.2, 1.0), roll=a, seg=6)
    fireflies(c, T[4], 0.5, 0.15, h + 0.2, 14); ground_glow(c, T[4], 0.46, top)
    # t5: crystals and crown
    crown(c, T[5], top + h + 0.2, 0.1); halo(c, T[5], 0.4, top + h * 0.5, 0.0); rune_ring(0.38, 10, 0.04, top, c.m.glow(2.0), T[5])
    for i in range(6):
        a = i * 1.05 + 0.3; d = ring_dir(a, 1.1)
        gem_mesh(0.05, V(math.cos(a) * 0.42, math.sin(a) * 0.42, top + 0.06), c.m.gem(1.6), T[5], stretch=2.2, rot=(0.3 * math.sin(a), 0.3 * math.cos(a), 0))
    fireflies(c, T[5], 0.55, 0.1, h + 0.3, 12, 0.02)

def vines(c, T, v):
    top = base(c, T[1], 0.5)
    H = [0.95, 0.85, 1.0][v]; W = [0.36, 0.42, 0.3][v]
    for s in (1, -1):
        cyl(0.055, H, V(s * W, 0, top + H / 2), c.m.stone(), T[1], verts=8, bevel=0, r2=0.045)
        cyl(0.075, 0.05, V(s * W, 0, top + 0.025), c.m.stone2(), T[1], verts=8, bevel=0)
    # arch beam: curved for v==1
    if v == 1:
        pts = [V(W * math.cos(a), 0, top + H - 0.02 + 0.12 * math.sin(a)) for a in [3.14 - 3.14 * i / 8 for i in range(9)]]
        tube(pts, [0.04] * 9, c.m.stone(), T[1], sides=6, name="arch")
    else:
        box((2 * W + 0.16, 0.09, 0.07), V(0, 0, top + H), c.m.stone(), T[1], bevel=0.01)
    zb = top + H - 0.02
    def vine(tier, x, y, L, ph):
        pts = [V(x + 0.03 * math.sin(ph + k * 1.1), y + 0.03 * math.cos(ph + k * 1.1), zb - L * k / 6) for k in range(7)]
        pts = [Vector((p.x, p.y, max(p.z, top + 0.12))) for p in pts]
        tube(pts, [0.012] * 6 + [0.006], c.m.secondary(), T[tier], sides=4, name="vine")
        for k in range(1, 7):
            d = V(math.cos(ph + k * 2.0), math.sin(ph + k * 2.0), -0.3)
            leaf(pts[k] + d * 0.03, d, 0.06, c.m.primary(), T[tier], scale=(0.5, 0.18, 1.0), roll=k, seg=6)
        return pts
    vs = []
    for i in range(5):
        x = -W + 2 * W * (i + 0.5) / 5; vs.append(vine(1, x, c.uni(-.03, .03), c.uni(0.35, 0.6), i * 1.3))
    # mid-height leaves on posts
    for s in (1, -1):
        for k in range(4):
            a = k * 1.6 + s
            leaf(V(s * W + math.cos(a) * 0.05, math.sin(a) * 0.05, top + 0.1 + k * 0.2), V(math.cos(a), math.sin(a), 0.3), 0.07, c.m.primary(), T[1], scale=(0.5, 0.18, 1.0), roll=k, seg=6)
    # t2: more, longer vines + a ground bush
    for i in range(6):
        x = -W + 2 * W * i / 5; vs.append(vine(2, x, c.uni(-.05, .05) + 0.05, c.uni(0.45, 0.75), i * 0.9 + 0.5))
    for i in range(5):
        a = i * 1.26; sphere(0.07, V(math.cos(a) * 0.4, math.sin(a) * 0.4 - 0.0, top + 0.04), c.m.primary(), T[2], scale=(1, 1, 0.7), seg=8)
    # t3: glowing flowers along the vines
    for i, p in enumerate(vs):
        q = p[3 + i % 3]
        for k in range(5):
            a = k * 1.26; d = ring_dir(a, 0.5)
            leaf(q + d * 0.025, d, 0.04, c.m.glow(1.6), T[3], scale=(0.45, 0.15, 1.0), roll=a, seg=6)
    # t4: fireflies, hanging lanterns, roots
    for i in range(3):
        x = -0.2 + 0.2 * i; tube([V(x, 0.05, zb), V(x, 0.05, zb - 0.1 - 0.05 * i)], [0.006, 0.006], c.m.metal(), T[4], sides=4)
        sphere(0.04, V(x, 0.05, zb - 0.14 - 0.05 * i), c.m.gem(1.6), T[4], seg=8)
    fireflies(c, T[4], 0.45, 0.15, H, 16); ground_glow(c, T[4], 0.46, top); roots(c, T[4], 0.5, 6, c.m.secondary(), h=top + 0.04)
    # t5: crown gem on arch, halo, runes
    crown(c, T[5], top + H + 0.2, 0.11); halo(c, T[5], 0.22, top + H + 0.2, 1.57, 0.012)
    for s in (1, -1): gem_mesh(0.06, V(s * W, 0, top + H + 0.1), c.m.gem(1.6), T[5])
    rune_ring(0.46, 10, 0.04, top, c.m.glow(2.0), T[5]); fireflies(c, T[5], 0.5, 0.1, H, 14, 0.02)

def lotus_flower(c, t, p, sz, nt, tier_gem=False, open_=0.7):
    for ring, (tilt, k, s) in enumerate([(0.9, nt, 1.0), (0.45, nt, 1.15)]):
        for i in range(k):
            a = 6.28 * (i + 0.5 * ring) / k; d = ring_dir(a, tilt if ring == 0 else open_ * 0.5)
            leaf(p + d * sz * 0.8 * s + V(0, 0, 0.0), d, sz * s, c.m.primary(), t, scale=(0.4, 0.12, 1.0), roll=a, seg=8)
    sphere(sz * 0.3, p + V(0, 0, sz * 0.15), c.m.glow(1.5), t, scale=(1, 1, 0.7), seg=8)

def lotus(c, T, v):
    R = 0.55
    lathe([(R, 0), (R * 1.03, 0.04), (R * 1.03, 0.1), (R * 0.93, 0.1), (R * 0.93, 0.06), (0, 0.06)], V(0, 0, 0), c.m.stone2(), T[1], seg=16, name="pond")
    lathe([(R * 0.93, 0.075), (0, 0.075)], V(0, 0, 0), c.m.glass(0.7), T[1], seg=16, name="water")
    for i in range(7):
        a = i * 0.9; rr = R * 1.0
        sphere(0.05, V(math.cos(a) * rr, math.sin(a) * rr, 0.1), c.m.stone(), T[1], scale=(1, 1, 0.7), seg=8)
    def pad(tier, x, y, r):
        lathe([(0, 0.082), (r, 0.086), (r * 1.02, 0.1), (r * 0.9, 0.092), (0, 0.082)], V(x, y, 0), c.m.primary(), T[tier], seg=12, name="pad")
    def stem_flower(tier, x, y, h, sz, nt):
        pts = [V(x + 0.02 * math.sin(k), y, 0.07 + h * k / 4) for k in range(5)]
        tube(pts, [0.014] * 5, c.m.secondary(), T[tier], sides=5, name="stem")
        lotus_flower(c, T[tier], pts[-1], sz, nt)
        return pts[-1]
    top = stem_flower(1, 0, 0, [0.5, 0.42, 0.58][v], [0.16, 0.18, 0.15][v], 7)
    for x, y, r in [(0.3, -0.12, 0.14), (-0.28, 0.2, 0.15), (0.12, 0.33, 0.12)]: pad(1, x, y, r)
    pad(1, -0.12, -0.32, 0.13)
    # t2: more pads, buds
    for x, y, r in [(-0.38, -0.12, 0.12), (0.35, 0.28, 0.11), (0.0, -0.42, 0.1), (0.05, 0.16, 0.1), (-0.15, 0.4, 0.09)]: pad(2, x, y, r)
    for x, y in [(0.3, -0.12), (-0.28, 0.2)]:
        pts = [V(x, y, 0.07 + 0.2 * k / 3) for k in range(4)]; tube(pts, [0.012] * 4, c.m.secondary(), T[2], sides=5)
        sphere(0.05, pts[-1] + V(0, 0, 0.04), c.m.primary(), T[2], scale=(0.7, 0.7, 1.3), seg=8)
    # t3: more open lotuses
    for x, y, h in [(0.3, -0.12, 0.28), (-0.28, 0.2, 0.22), (-0.12, -0.32, 0.18)]:
        stem_flower(3, x, y, h, 0.1, 6)
    # t4: fireflies, reeds, glow ring
    for i in range(6):
        a = i * 1.05 + 0.4; x = math.cos(a) * 0.46; y = math.sin(a) * 0.46
        tube([V(x, y, 0.07), V(x * 1.02, y * 1.02, 0.3), V(x * 1.05, y * 1.05, 0.5 + 0.05 * i % 2)], [0.014, 0.01, 0.006], c.m.primary(), T[4], sides=4)
        sphere(0.02, V(x * 1.05, y * 1.05, 0.5 + 0.05 * i % 2), c.m.glow(1.6), T[4], seg=6)
    fireflies(c, T[4], 0.5, 0.2, 0.75, 16)
    torus(R * 0.98, 0.01, V(0, 0, 0.1), c.m.glow(1.6), T[4], seg=48, minor=6)
    # t5: crown gem above main lotus, halo, runes
    crown(c, T[5], top.z + 0.25, 0.1); halo(c, T[5], 0.25, top.z + 0.1, 0.0); halo(c, T[5], 0.4, top.z - 0.1, 0.0, 0.009)
    rune_ring(R * 1.12, 12, 0.04, 0.05, c.m.glow(2.0), T[5]); fireflies(c, T[5], 0.6, 0.1, 0.9, 14, 0.02)

# ---------------------------------------------------------------- entry
def build(c):
    c.root("tree")
    T = [None] + [c.tier(i) for i in range(1, 6)]
    kind = c.seed % 10; v = (c.seed // 10) % 3
    if kind == 0: make_tree(c, T, v, "gem")
    elif kind == 1: flower(c, T, v)
    elif kind == 2: mushrooms(c, T, v)
    elif kind == 3: make_tree(c, T, v, "bonsai")
    elif kind == 4: make_tree(c, T, v, "coral")
    elif kind == 5: make_tree(c, T, v, "willow")
    elif kind == 6: pine(c, T, v)
    elif kind == 7: cactus(c, T, v)
    elif kind == 8: vines(c, T, v)
    else: lotus(c, T, v)

NOUNS = ["Tree", "Bloom", "Grove", "Bonsai", "Mushroom", "Coral", "Vine", "Orchard"]
looks.run("trees", "world", build, NOUNS, default_seeds=range(0, 30), tags=("tree", "plant"))
