"""MAGES avatar family: 30 spell-casting figurines. Sub-type = seed % 10:
0 pointed-hat wizard, 1 hooded sage, 2 witch (broom + cat/potion), 3 druid (antlers, leaves), 4 alchemist (goggles, flasks),
5 bard (lute), 6 oracle (floating orb), 7 warlock (friendly horns), 8 priest (halo), 9 storm mage (lightning staff).
Tiers: 1 hero+plinth+prop, 2 trims/belt/bracers, 3 mantle/pauldrons/runes/bigger prop, 4 rune ring+gems+bright prop,
5 wings of light, floating crown, aura sparks. Faces +Y locally; root turned to face the render camera."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from looks import *
import looks
import bmesh

PI = math.pi
NOUNS = ["Mage", "Witch", "Sage", "Druid", "Alchemist", "Bard", "Oracle", "Warlock"]
TYPES = ["wizard", "sage", "witch", "druid", "alchemist", "bard", "oracle", "warlock", "priest", "storm"]


def lathe(profile, verts, mat, parent, folds=0, wob=0.0):
    bm = bmesh.new(); rings = []
    z0, z1 = profile[0][0], profile[-1][0]
    for z, r in profile:
        k = 1 - (z - z0) / (z1 - z0)
        rings.append([bm.verts.new((math.cos(2 * PI * i / verts) * r * (1 + wob * k * math.sin(folds * 2 * PI * i / verts)),
                                    math.sin(2 * PI * i / verts) * r * (1 + wob * k * math.sin(folds * 2 * PI * i / verts)), z))
                      for i in range(verts)])
    for j in range(len(rings) - 1):
        for i in range(verts):
            bm.faces.new((rings[j][i], rings[j][(i + 1) % verts], rings[j + 1][(i + 1) % verts], rings[j + 1][i]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("lathe"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("lathe", me); bpy.context.scene.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat); o.parent = parent
    return o


def between(p0, p1, r0, r1, mat, parent, verts=10):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    return cyl(r=r0, h=d.length, loc=tuple((p0 + p1) / 2), material=mat, parent=parent, verts=verts, bevel=0,
               rot=tuple(d.to_track_quat('Z', 'Y').to_euler()), r2=r1)


def ell(size, loc, mat, parent, seg=12, rot=None):
    o = sphere(1.0, (0, 0, 0), mat, parent, scale=size, seg=seg)
    if rot is not None: o.rotation_euler = rot
    o.location = loc
    return o


def chain(pts, r0, r1, mat, parent, verts=8):
    n = len(pts) - 1
    for i in range(n):
        a = r0 + (r1 - r0) * i / n; b = r0 + (r1 - r0) * (i + 1) / n
        between(pts[i], pts[i + 1], a, b, mat, parent, verts)


def build(c):
    m = c.m
    root = c.root("mage")
    root.rotation_euler = (0, 0, -0.78)
    t1, t2, t3, t4, t5 = [c.tier(i) for i in range(1, 6)]
    ty = TYPES[c.seed % 10]
    var = c.seed // 10
    rng = c.rng

    # materials
    cloth, prim, sec, skin, metal = m.cloth(), m.primary(), m.secondary(), m.skin(), m.metal()
    wood = m.custom("Wood", (0.36, 0.22, 0.12), 0, 0.8)
    white = m.custom("Fur", (0.93, 0.92, 0.9), 0, 0.9)
    dark = m.custom("Dark", (0.02, 0.015, 0.04), 0, 1.0)
    eye_glow = m.custom("Eye", (1.0, 0.95, 0.7), 0, 0.4, emit=(1.0, 0.92, 0.6), strength=3.0)
    leafm = m.custom("Leaf", (0.25, 0.65, 0.25), 0, 0.7)
    hat_m = sec if rng.random() < 0.5 else prim
    if ty == "witch": hat_m = sec
    if hat_m is cloth: hat_m = sec

    hooded = ty in ("sage", "warlock") or (ty in ("oracle", "druid") and var == 1) or (ty == "wizard" and var == 2)
    beard = ty in ("wizard", "sage", "druid", "priest") and rng.random() < 0.7
    if ty == "wizard" and var == 0: beard = True
    flare = c.uni(0.22, 0.31) * (1.1 if ty in ("witch", "priest", "oracle") else 1.0)
    bell = rng.random() < 0.55
    scarf = rng.random() < 0.5 and ty not in ("priest",)
    sleeve_r = c.uni(0.045, 0.06)

    # ---- plinth ----
    cyl(0.36, 0.06, (0, 0, 0.03), m.stone2(), t1, verts=32, bevel=0.012)
    cyl(0.31, 0.02, (0, 0, 0.065), m.stone(), t1, verts=32, bevel=0.005)
    # ---- robe ----
    hem_z = 0.065
    if ty == "alchemist": flare *= 0.85
    prof = [(hem_z, flare), (0.12, flare * 0.95), (0.3, flare * 0.62), (0.45, 0.165), (0.58, 0.14), (0.66, 0.09)]
    if ty in ("druid", "warlock"): prof[0] = (hem_z, flare * 0.95)
    lathe(prof, 28, cloth, t1, folds=int(c.uni(5, 9)), wob=0.035 if flare > 0.25 else 0.015)
    ell((0.19, 0.13, 0.09), (0, 0, 0.57), cloth, t1, 14)
    # feet peeking
    for s in (-1, 1):
        ell((0.05, 0.075, 0.035), (s * 0.075, 0.17, 0.095), wood, t1, 8)

    # ---- head ----
    hz = 0.74
    if hooded:
        ell((0.21, 0.2, 0.2), (0, -0.02, hz + 0.01), hat_m, t1, 16)
        ell((0.16, 0.12, 0.15), (0, 0.095, hz), dark, t1, 14)
        for s in (-1, 1): sphere(0.026, (s * 0.058, 0.188, hz + 0.01), eye_glow, t1, seg=8)
        cone(0.14, 0.2, (0, -0.1, hz + 0.2), hat_m, t1, verts=12, r2=0.0, rot=(-0.5, 0, 0))
        if ty == "sage": ell((0.2, 0.1, 0.07), (0, 0.05, 0.64), hat_m, t1, 12)
    else:
        ell((0.175, 0.165, 0.17), (0, 0, hz), skin, t1, 16)
        for s in (-1, 1):
            sphere(0.021, (s * 0.062, 0.145, hz + 0.015), dark, t1, seg=8)
            sphere(0.022, (s * 0.1, 0.12, hz - 0.035), m.custom("Blush", (1.0, 0.5, 0.5), 0, 0.8), t1, scale=(1, 0.5, 0.7), seg=8)
        sphere(0.025, (0, 0.165, hz - 0.02), skin, t1, seg=8)
        # smile
        torus(0.03, 0.005, (0, 0.15, hz - 0.055), dark, t1, rot=(PI / 2 - 0.3, 0, 0), seg=12, minor=4)
    if beard:
        ell((0.13, 0.09, 0.16), (0, 0.09, hz - 0.2), white, t1, 12, rot=(0.15, 0, 0))
        cone(0.1, 0.16, (0, 0.1, hz - 0.36), white, t1, verts=10, r2=0.01, rot=(PI, 0, 0))

    htop = hz + 0.18
    # ---- headgear ----
    if ty in ("wizard", "witch"):
        bw = 0.3 if ty == "witch" else 0.27
        hh = c.uni(0.34, 0.5)
        cyl(bw, 0.025, (0, 0, hz + 0.1), hat_m, t1, verts=24, bevel=0.005)
        if ty == "witch": cyl(bw * 0.7, 0.03, (0, 0, hz + 0.1), hat_m, t1, verts=24, bevel=0.0)
        cone(0.19, hh * 0.55, (0, 0, hz + 0.1 + hh * 0.275), hat_m, t1, verts=20, r2=0.1)
        zt = hz + 0.1 + hh * 0.55
        cone(0.1, hh * 0.55, (0, -0.1 * c.uni(0.8, 1.4), zt + hh * 0.25), hat_m, t1, verts=16, r2=0.0, rot=(0.45, 0, 0))
        cyl(0.192, 0.045, (0, 0, hz + 0.13), prim if hat_m is sec else sec, t1, verts=20, bevel=0.0, r2=0.17)
        if ty == "wizard" and rng.random() < 0.6:
            for i in range(3): gem_mesh(0.02, (0.14 * math.cos(i * 1.1 + 0.4), 0.14 * math.sin(i * 1.1 + 0.4) + 0.05, hz + 0.3 + 0.1 * i), m.gem(), t1)
        htop = zt + hh * 0.5
    elif ty == "druid":
        for s in (-1, 1):
            pts = [(s * 0.09, 0, hz + 0.13), (s * 0.17, -0.01, hz + 0.24), (s * 0.2, -0.03, hz + 0.37), (s * 0.25, -0.05, hz + 0.48)]
            chain(pts, 0.025, 0.012, wood, t1)
            chain([pts[1], (s * 0.1, -0.02, hz + 0.34)], 0.017, 0.008, wood, t1)
            chain([pts[2], (s * 0.3, -0.03, hz + 0.37)], 0.015, 0.007, wood, t1)
        for i in range(8):
            a = i / 8 * 2 * PI
            ell((0.045, 0.02, 0.03), (0.16 * math.cos(a), 0.16 * math.sin(a), hz + 0.1), leafm, t1, 6,
                rot=(0, 0.5, a))
        htop = hz + 0.5
    elif ty == "alchemist":
        ell((0.19, 0.18, 0.12), (0, -0.01, hz + 0.1), hat_m, t1, 14)
        torus(0.06, 0.016, (0.075, 0.085, hz + 0.1), metal, t1, rot=(1.1, 0, 0), seg=14, minor=6)
        torus(0.06, 0.016, (-0.075, 0.085, hz + 0.1), metal, t1, rot=(1.1, 0, 0), seg=14, minor=6)
        for s in (-1, 1): sphere(0.05, (s * 0.075, 0.09, hz + 0.1), m.glass(0.7), t1, scale=(1, 0.3, 1), seg=10)
        cyl(0.19, 0.03, (0, 0, hz + 0.1), prim, t1, verts=16, bevel=0)
        htop = hz + 0.22
    elif ty == "bard":
        ell((0.2, 0.2, 0.09), (0, -0.01, hz + 0.1), hat_m, t1, 14)
        cyl(0.26, 0.02, (0.03, 0.04, hz + 0.1), hat_m, t1, verts=20, bevel=0.0, rot=(0.15, -0.1, 0))
        between((-0.1, -0.12, hz + 0.16), (-0.24, -0.2, hz + 0.34), 0.012, 0.004, prim, t1)
        ell((0.025, 0.012, 0.11), (-0.17, -0.16, hz + 0.27), m.custom("Feather", (0.95, 0.9, 0.7), 0, 0.7), t1, 8, rot=(0.7, 0.2, 0.9))
        htop = hz + 0.35
    elif ty == "oracle":
        for i in range(7):
            a = PI * 0.2 + i / 6 * PI * 0.6
            sphere(0.012, (0.17 * math.cos(a + PI / 2 - 0.4 * 0), 0.17 * math.sin(a + PI / 2) * 0.9, hz + 0.1), metal, t1, seg=6)
        torus(0.175, 0.012, (0, 0, hz + 0.1), metal, t1, seg=24, minor=6)
        gem_mesh(0.045, (0, 0.17, hz + 0.1), m.gem(), t1)
        ell((0.2, 0.19, 0.14), (0, -0.03, hz + 0.03), hat_m, t1, 12) if not hooded else None
        if not hooded:
            # long veil tail
            ell((0.12, 0.03, 0.22), (0, -0.15, hz - 0.1), hat_m, t1, 10)
        htop = hz + 0.22
    elif ty == "warlock":
        for s in (-1, 1):
            pts = [(s * 0.12, 0.0, hz + 0.1), (s * 0.2, 0.0, hz + 0.17), (s * 0.27, 0.0, hz + 0.28), (s * 0.27, 0.0, hz + 0.41)]
            chain(pts, 0.045, 0.012, m.custom("Horn", (0.92, 0.88, 0.78), 0, 0.5), t1, 10)
        htop = hz + 0.42
    elif ty == "priest":
        ell((0.17, 0.16, 0.1), (0, -0.01, hz + 0.1), white, t1, 12)
        cone(0.12, 0.2, (0, -0.02, hz + 0.22), white, t1, verts=4, r2=0.04)
        box((0.015, 0.012, 0.07), (0, 0.03, hz + 0.24), metal, t1, bevel=0.003)
        box((0.05, 0.012, 0.015), (0, 0.03, hz + 0.25), metal, t1, bevel=0.003)
        torus(0.15, 0.012, (0, 0, hz + 0.42), m.glow(2.0), t1, seg=24, minor=6)
        htop = hz + 0.45
    elif ty == "storm":
        for i in range(5):
            a = (i - 2) * 0.5
            cone(0.05, 0.17, (math.sin(a) * 0.1, 0.0 - 0.02 * abs(i - 2), hz + 0.17 + 0.03 * (2 - abs(i - 2))), prim, t1, verts=8, r2=0.0,
                 rot=(-0.3 + 0.15 * abs(i - 2), a * 0.7, 0))
        ell((0.18, 0.17, 0.09), (0, -0.01, hz + 0.1), sec, t1, 12)
        gem_mesh(0.03, (0, 0.16, hz + 0.1), m.gem(), t1)
        htop = hz + 0.36
    elif ty == "sage":
        htop = hz + 0.3

    # ---- scarf ----
    if scarf:
        torus(0.115, 0.04, (0, 0.0, 0.64), prim, t1, seg=20, minor=8)
        box((0.06, 0.02, 0.18), (0.07, 0.115, 0.55), prim, t1, bevel=0.005, rot=(0.0, 0.1, 0.0))

    # ---- arms and hands ----
    RH = Vector((0.27, 0.17, 0.46)); LH = Vector((-0.22, 0.17, 0.42))
    if ty == "bard": RH = Vector((0.08, 0.25, 0.38)); LH = Vector((-0.12, 0.2, 0.56))
    if ty == "oracle": RH = Vector((0.24, 0.2, 0.5)); LH = Vector((-0.24, 0.17, 0.5))
    if ty == "alchemist": LH = Vector((-0.2, 0.2, 0.45))
    for s, H in ((1, RH), (-1, LH)):
        sh = Vector((s * 0.18, 0.0, 0.57))
        wr = sh + (H - sh) * 0.82
        between(sh, wr, 0.065, sleeve_r + (0.04 if bell else 0.0), cloth, t1, 10)
        if bell: between(wr, H + (wr - H).normalized() * -0.0, sleeve_r + 0.04, sleeve_r + 0.075, cloth, t1, 10)
        sphere(0.05, tuple(H + (H - wr).normalized() * 0.03), skin, t1, seg=10)
    # ---- props ----
    P = Vector((0.27, 0.17, 1.0)); ps = 0.12   # focus point of the signature prop, and size

    def staff(top):
        x, y = RH.x, RH.y
        h = c.uni(0.95, 1.1)
        if ty == "druid":
            chain([(x, y, 0.065), (x + 0.02, y, 0.4), (x - 0.02, y, 0.75), (x, y, h)], 0.03, 0.022, wood, t1)
        else:
            cyl(0.022, h, (x, y, 0.065 + h / 2), wood, t1, verts=8, bevel=0.0)
        tp = Vector((x, y, h))
        if top == "orb":
            for i in range(3):
                a = i * 2.09
                between((x, y, h - 0.03), (x + 0.06 * math.cos(a), y + 0.06 * math.sin(a), h + 0.1), 0.014, 0.01, metal, t1, 6)
            sphere(0.07, (x, y, h + 0.07), m.gem(), t1, seg=14)
            return tp + Vector((0, 0, 0.07))
        if top == "ring":
            torus(0.08, 0.016, (x, y, h + 0.09), metal, t1, rot=(PI / 2, 0, -0.78), seg=24, minor=8)
            sphere(0.04, (x, y, h + 0.09), m.glow(), t1, seg=10)
            return tp + Vector((0, 0, 0.09))
        if top == "crystal":
            gem_mesh(0.06, (x, y, h + 0.1), m.gem(), t1, stretch=2.2)
            for i in range(3):
                a = i * 2.09
                gem_mesh(0.03, (x + 0.07 * math.cos(a), y + 0.07 * math.sin(a), h + 0.03), m.gem(), t1, stretch=2.0, rot=(0.4 * math.sin(a), -0.4 * math.cos(a), 0))
            return tp + Vector((0, 0, 0.1))
        if top == "leaf":
            for i in range(5):
                a = i * 1.26
                ell((0.06, 0.018, 0.025), (x + 0.05 * math.cos(a), y + 0.05 * math.sin(a), h + 0.02 + 0.03 * i), leafm, t1, 6, rot=(0, -0.6, a))
            sphere(0.045, (x, y, h + 0.15), m.gem(), t1, seg=10)
            return tp + Vector((0, 0, 0.12))
        if top == "sun":
            torus(0.085, 0.014, (x, y, h + 0.1), metal, t1, rot=(PI / 2, 0, -0.78), seg=24, minor=6)
            for i in range(8):
                a = i * PI / 4
                dx, dz = math.cos(a), math.sin(a)
                ca = math.cos(-0.78); sa = math.sin(-0.78)
                cone(0.012, 0.07, (x + dx * 0.125 * ca, y + dx * 0.125 * sa, h + 0.1 + dz * 0.125), metal, t1, verts=6, r2=0.0,
                     rot=(0, 0, 0))
            sphere(0.05, (x, y, h + 0.1), m.glow(), t1, seg=12)
            return tp + Vector((0, 0, 0.1))
        if top == "bolt":
            pts = [(0, 0, 0.3), (0.06, 0, 0.17), (-0.02, 0, 0.14), (0.05, 0, 0.0), (-0.03, 0, -0.02), (0.0, 0, -0.1)]
            chain([(x + p[0] * 0.8, y + p[1], h + 0.05 + p[2] * 0.8 + 0.1) for p in pts], 0.02, 0.012, m.glow(2.0), t1, 6)
            ell((0.1, 0.07, 0.05), (x - 0.01, y, h + 0.4), white, t1, 8)
            ell((0.06, 0.05, 0.04), (x + 0.07, y, h + 0.39), white, t1, 8)
            ell((0.06, 0.05, 0.04), (x - 0.08, y, h + 0.38), white, t1, 8)
            return tp + Vector((0, 0, 0.18))

    if ty == "wizard": P = staff("orb"); ps = 0.1
    elif ty == "sage": P = staff("ring"); ps = 0.1
    elif ty == "druid": P = staff("leaf"); ps = 0.1
    elif ty == "warlock": P = staff("crystal"); ps = 0.11
    elif ty == "priest": P = staff("sun"); ps = 0.12
    elif ty == "storm": P = staff("bolt"); ps = 0.14
    elif ty == "witch":
        # broom held upright-ish in right hand
        x, y = RH.x, RH.y
        between((x, y, 0.075), (x + 0.04, y - 0.02, 1.0), 0.02, 0.018, wood, t1, 8)
        cone(0.09, 0.2, (x, y, 0.17), m.custom("Straw", (0.85, 0.7, 0.3), 0, 0.9), t1, verts=12, r2=0.025, rot=(PI, 0, 0))
        cyl(0.04, 0.03, (x, y, 0.29), prim, t1, verts=10, bevel=0)
        gem_mesh(0.035, (x + 0.04, y - 0.02, 1.04), m.gem(), t1)
        P = Vector((x + 0.04, y - 0.02, 1.04)); ps = 0.08
        catm = m.custom("Cat", (0.05, 0.04, 0.08), 0, 0.8)
        if rng.random() < 0.6:
            ell((0.07, 0.1, 0.08), (-0.22, 0.2, 0.12), catm, t1, 10)
            sphere(0.06, (-0.22, 0.29, 0.2), catm, t1, seg=10)
            for s in (-1, 1):
                cone(0.02, 0.05, (-0.22 + s * 0.035, 0.29, 0.27), catm, t1, verts=4, r2=0.0)
                sphere(0.011, (-0.22 + s * 0.026, 0.343, 0.21), eye_glow, t1, seg=6)
            chain([(-0.22, 0.12, 0.1), (-0.3, 0.07, 0.12), (-0.33, 0.1, 0.2), (-0.3, 0.16, 0.23)], 0.016, 0.01, catm, t1, 6)
        else:
            sphere(0.09, (-0.23, 0.22, 0.15), m.custom("Cauldron", (0.1, 0.1, 0.12), 0.5, 0.4), t1, seg=12)
            sphere(0.07, (-0.23, 0.22, 0.2), m.glow(1.2), t1, scale=(1, 1, 0.3), seg=10)
    elif ty == "alchemist":
        H = RH
        x, y = H.x, H.y
        sphere(0.085, (x + 0.02, y + 0.03, H.z + 0.12), m.glass(0.6), t1, seg=14)
        sphere(0.065, (x + 0.02, y + 0.03, H.z + 0.1), m.glow(1.5), t1, seg=12)
        cyl(0.025, 0.1, (x + 0.02, y + 0.03, H.z + 0.23), m.glass(0.6), t1, verts=10, bevel=0)
        cyl(0.03, 0.03, (x + 0.02, y + 0.03, H.z + 0.3), wood, t1, verts=10, bevel=0)
        P = Vector((x + 0.02, y + 0.03, H.z + 0.14)); ps = 0.09
        # plinth flasks
        for i, (fx, fy) in enumerate(((-0.25, 0.2), (-0.15, 0.27), (-0.3, 0.1))):
            sphere(0.045, (fx, fy, 0.1), m.glass(0.6), t1, seg=10)
            cyl(0.015, 0.06, (fx, fy, 0.17), m.glass(0.6), t1, verts=8, bevel=0)
            sphere(0.03, (fx, fy, 0.095), m.custom("Pot%d" % i, [(1, .3, .5), (.3, 1, .5), (.4, .6, 1)][i], 0, 0.3, emit=[(1, .3, .5), (.3, 1, .5), (.4, .6, 1)][i], strength=1.0), t1, seg=8)
        # bandolier
        between((-0.17, 0.05, 0.62), (0.17, 0.08, 0.38), 0.02, 0.02, wood, t1, 8)
    elif ty == "bard":
        ell((0.12, 0.05, 0.15), (0.0, 0.24, 0.4), wood, t1, 14, rot=(0.0, 0.5, 0.0))
        ell((0.05, 0.02, 0.06), (0.0, 0.275, 0.4), dark, t1, 8, rot=(0.0, 0.5, 0.0))
        between((0.05, 0.24, 0.47), (-0.14, 0.2, 0.72), 0.022, 0.018, wood, t1, 8)
        box((0.07, 0.04, 0.05), (-0.15, 0.2, 0.75), metal, t1, bevel=0.005)
        for s in (-1, 1): sphere(0.012, (-0.15 + s * 0.045, 0.2, 0.76), metal, t1, seg=6)
        for i in range(3):
            sphere(0.022, (0.28 + 0.06 * i, 0.12 - 0.05 * i, 0.82 + 0.08 * i), m.glow(2.0), t1, seg=8)
            between((0.29 + 0.06 * i, 0.12 - 0.05 * i, 0.83 + 0.08 * i), (0.29 + 0.06 * i, 0.12 - 0.05 * i, 0.93 + 0.08 * i), 0.006, 0.006, m.glow(2.0), t1, 5)
        P = Vector((0.05, 0.25, 0.42)); ps = 0.14
    elif ty == "oracle":
        sphere(0.04, (0.24, 0.2, 0.52), skin, t1, seg=6) if False else None
        cyl(0.06, 0.02, (0.24, 0.2, 0.55), metal, t1, verts=12, bevel=0.004, r2=0.04)
        sphere(0.1, (0.24, 0.2, 0.7), m.glass(0.55), t1, seg=16)
        sphere(0.06, (0.24, 0.2, 0.7), m.glow(2.0), t1, seg=12)
        # floating star in left
        gem_mesh(0.05, (-0.24, 0.2, 0.62), m.gem(), t1, stretch=1.4)
        for i in range(3):
            sphere(0.012, (0.24 + 0.14 * math.cos(i * 2.1), 0.2 + 0.14 * math.sin(i * 2.1), 0.72), m.glow(2), t1, seg=6)
        P = Vector((0.24, 0.2, 0.7)); ps = 0.1
    # left-hand extra props
    if ty in ("wizard", "warlock"):
        sphere(0.04, (LH.x, LH.y + 0.02, LH.z + 0.12), m.glow(2.5), t1, seg=10)
    if ty in ("sage", "priest"):
        box((0.1, 0.03, 0.14), (LH.x, LH.y + 0.02, LH.z + 0.07), prim, t1, bevel=0.006, rot=(0.4, 0, 0))
        box((0.08, 0.012, 0.115), (LH.x, LH.y + 0.037, LH.z + 0.07), white, t1, bevel=0.002, rot=(0.4, 0, 0))
    if ty == "druid":
        for i in range(3):
            ell((0.05, 0.02, 0.03), (LH.x + 0.02 * i, LH.y + 0.02, LH.z + 0.08 + 0.04 * i), leafm, t1, 6, rot=(0.3, 0.5 * i, i))
    if ty == "storm":
        sphere(0.045, (LH.x, LH.y + 0.02, LH.z + 0.12), m.glow(3.0), t1, seg=10)

    # ================= TIER 2: trims, belt, bracers =================
    torus(flare * 0.97, 0.016, (0, 0, 0.09), prim, t2, seg=40, minor=8)
    torus(flare * 0.55, 0.0, (0, 0, 0.3), prim, t2, seg=8, minor=3) if False else None
    cyl(0.168, 0.06, (0, 0, 0.46), m.custom("Belt", (0.3, 0.17, 0.1), 0, 0.7), t2, verts=24, bevel=0.005)
    box((0.06, 0.02, 0.055), (0, 0.168, 0.46), metal, t2, bevel=0.006)
    gem_mesh(0.022, (0, 0.18, 0.46), m.gem(), t2)
    for i in range(c.pick([2, 3, 4])):
        a = (i + 1.3) * 0.7
        sphere(0.025, (0.17 * math.cos(a + 1.2), 0.17 * math.sin(a + 1.2) * 0.8, 0.42), wood, t2, seg=6) if i < 2 else None
    for s, H in ((1, RH), (-1, LH)):
        sh = Vector((s * 0.18, 0.0, 0.57)); wr = sh + (H - sh) * 0.86
        cyl(0.06, 0.04, tuple(wr), metal, t2, verts=12, bevel=0.004, rot=tuple((H - sh).to_track_quat('Z', 'Y').to_euler()))
    torus(0.118, 0.014, (0, 0.0, 0.625), metal, t2, seg=24, minor=6)
    for s in (-1, 1): box((0.012, 0.018, 0.34), (s * 0.04, 0.165, 0.38), prim, t2, bevel=0.003)

    # ================= TIER 3: mantle, runes, bigger prop =================
    lathe([(0.45, 0.25), (0.5, 0.235), (0.58, 0.2), (0.66, 0.13), (0.68, 0.11)], 24, prim, t3, folds=6, wob=0.03)
    for s in (-1, 1):
        ell((0.085, 0.085, 0.06), (s * 0.2, 0.0, 0.62), metal, t3, 10)
        for k in range(3):
            cone(0.014, 0.05, (s * (0.23 + 0.0 * k), -0.04 + 0.04 * k, 0.665), metal, t3, verts=6, r2=0.0, rot=(0, s * 0.7, 0))
    for i in range(5):
        a = -0.5 + i * 0.25
        rune(i * 5 + c.seed, 0.03, (math.sin(a) * 0.2, math.cos(a) * 0.2 - 0.0, 0.2 + 0.0 * i + 0.02 * abs(i - 2)), m.glow(1.6), t3,
             rot=(PI / 2, 0, -a))
    for s in (-1, 1): rune(c.seed + s, 0.03, (s * 0.16, 0.08, 0.4), m.glow(1.6), t3, rot=(PI / 2, 0, 0)) if False else None
    sphere(ps * 1.45, tuple(P), m.glass(0.28), t3, seg=14)
    rr = rune_ring(ps * 1.9, 6, 0.02, 0.0, m.glow(2.0), t3, tilt=0.0)
    rr.location = tuple(P)
    gem_mesh(0.035, (0, 0.17, 0.66), m.gem(1.6), t3)

    # ================= TIER 4: orbit ring, gems, bright prop =================
    ring = rune_ring(0.46, 12, 0.05, 0.0, m.glow(2.2), t4)
    ring.location = (0, 0, 0.62); ring.rotation_euler = (0.25, -0.15, 0)
    torus(0.46, 0.008, (0, 0, 0.62), metal, t4, rot=(0.25, -0.15, 0), seg=48, minor=6)
    for i in range(6):
        a = i * PI / 3 + 0.4
        p = Vector((0.46 * math.cos(a), 0.46 * math.sin(a), 0))
        p.rotate(Matrix.Rotation(0.25, 3, 'X') @ Matrix.Rotation(-0.15, 3, 'Y') if False else __import__('mathutils').Euler((0.25, -0.15, 0)))
        gem_mesh(0.045, (p.x, p.y, 0.62 + p.z + 0.0), m.gem(2.0), t4, stretch=1.6)
    sphere(ps * 0.8, tuple(P), m.glow(5.0), t4, seg=12)
    for i in range(8):
        a = i * 0.8
        sphere(0.012, (P.x + 0.2 * math.cos(a), P.y + 0.2 * math.sin(a), P.z + 0.1 * math.sin(a * 2)), m.glow(4.0), t4, seg=6)
    torus(0.33, 0.012, (0, 0, 0.075), m.glow(2.5), t4, seg=40, minor=6)

    # ================= TIER 5: wings, crown, aura =================
    wing_a = m.glass(0.55); wing_b = m.glow(1.0)
    for s in (-1, 1):
        root_p = Vector((s * 0.07, -0.14, 0.62))
        for row, (L0, ang0, mt) in enumerate(((0.7, 28, wing_a), (0.58, 40, wing_b), (0.42, 58, wing_a))):
            for i in range(6 - row):
                a = math.radians(ang0 + i * 20)
                d = Vector((s * math.sin(a), -0.45 - 0.05 * row, math.cos(a) * 0.9)).normalized()
                L = L0 - 0.045 * i
                ell((0.055, 0.008, L / 2), tuple(root_p + d * L / 2), mt, t5, 8, rot=tuple(d.to_track_quat('Z', 'Y').to_euler()))
    cz = htop + 0.12
    torus(0.13, 0.014, (0, 0, cz), metal, t5, seg=28, minor=6)
    for i in range(7):
        a = i / 7 * 2 * PI
        cone(0.02, 0.09 if i % 2 else 0.12, (0.13 * math.cos(a), 0.13 * math.sin(a), cz + 0.06), metal, t5, verts=6, r2=0.0)
        gem_mesh(0.02, (0.13 * math.cos(a), 0.13 * math.sin(a), cz + (0.125 if i % 2 else 0.155)), m.gem(2.4), t5)
    torus(0.19, 0.01, (0, 0, cz + 0.02), m.glow(3.0), t5, rot=(0.2, 0, 0), seg=32, minor=6)
    cyl(0.5, 0.01, (0, 0, 0.07), m.glass(0.22), t5, verts=40, bevel=0)
    for i in range(18):
        a = rng.uniform(0, 2 * PI); r = rng.uniform(0.35, 0.65); z = rng.uniform(0.1, 1.4)
        sphere(rng.uniform(0.012, 0.026), (r * math.cos(a), r * math.sin(a), z), m.glow(4.0), t5, seg=6)
    for i in range(5):
        a = i * 1.25
        gem_mesh(0.03, (0.36 * math.cos(a), 0.36 * math.sin(a), 0.1), m.gem(2.5), t5, stretch=2.4)


looks.run("mages", "avatar", build, NOUNS, default_seeds=range(0, 30), tags=("avatar", "mage"))
