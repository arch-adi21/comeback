"""Family: creatures. Stylised creature statues on a plinth. 12 sub-types chosen by seed (name noun matches the animal).
Original, procedural, CC0. Creatures face +X (the 3/4 camera sits at +X,+Y)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from looks import *
import looks
from mathutils import Vector, Matrix

YAW = 0.4
YAWV = [0.4]
YAWS = {'whale': -0.9, 'tortoise': 0.15, 'serpent': 0.0, 'golem': 0.2}
G = 0.12           # plinth top
NOUNS = ["Dragon", "Owl", "Fox", "Whale", "Phoenix", "Golem", "Tortoise", "Stag", "Wolf", "Serpent", "Griffin", "Octopus"]
PI = math.pi

# ---------------- helpers ----------------
def V(*a): return Vector(a[0] if len(a) == 1 else a)

def limb(a, b, r0, r1, mat, par, verts=10):
    a, b = V(a), V(b); d = b - a
    return cyl(r0, d.length, tuple((a + b) / 2), mat, par, verts=verts, bevel=0, rot=tuple(d.to_track_quat('Z', 'Y').to_euler()), r2=r1)

def ell(loc, sc, mat, par, rot=(0, 0, 0), seg=14):
    o = sphere(1.0, (0, 0, 0), mat, par, scale=sc, seg=seg); o.rotation_euler = rot; o.location = loc; return o

def _frame(d, up):
    x = V(d).normalized(); z = V(up) - V(up).project(x)
    if z.length < 1e-4: z = V(0, 0, 1) - V(0, 0, 1).project(x)
    if z.length < 1e-4: z = V(0, 1, 0)
    z.normalize(); y = z.cross(x)
    return Matrix((x, y, z)).transposed().to_euler()

def blade(a, b, w, t, mat, par, up=(0, 0, 1), seg=10):
    a, b = V(a), V(b)
    return ell(tuple((a + b) / 2), ((b - a).length / 2, w, t), mat, par, rot=tuple(_frame(b - a, up)), seg=seg)

def poly(pts, mat, par, thick=0.014):
    """Triangle fan around pts[0], thickened. For wing membranes."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    for i in range(1, len(vs) - 1):
        try: bm.faces.new((vs[0], vs[i], vs[i + 1]))
        except Exception: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("poly"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("membrane", me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat); o.parent = par
    md = o.modifiers.new("Solid", 'SOLIDIFY'); md.thickness = thick; md.offset = 0
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Solid")
    return o

def ring_ell(rx, ry, r, loc, mat, par, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=r, major_segments=40, minor_segments=8, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = (rx, ry, 1); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat); o.parent = par
    for p in o.data.polygons: p.use_smooth = True
    return o

def eyes_pair(A, t, m, x, y, z, r):
    for s in (1, -1):
        ell((x, s * y, z), (r, r, r), m.stone(), t, seg=10)
        ell((x + r * .45, s * y * 1.02, z + r * .25), (r * .4, r * .4, r * .4), m.cloth(), t, seg=8)  # sparkle
        A["eyes"].append(((x, s * y, z), r))

def plinth(c, T, r):
    m = c.m; verts = c.pick([8, 12, 16]); ru = r * 0.86
    cyl(r, 0.07, (0, 0, 0.035), m.stone(), T[1], verts=verts, bevel=0.012)
    cyl(ru, 0.05, (0, 0, 0.095), m.stone2(), T[1], verts=verts, bevel=0.01)
    # small flat stones around the edge for charm
    for i in range(c.pick([0, 3, 5])):
        a = c.uni(0, 2 * PI)
        ell((ru * .8 * math.cos(a), ru * .8 * math.sin(a), G + .01), (.06, .05, .03), m.stone(), T[1], seg=8)
    return verts, ru

# ---------------- sub-types: each returns anchors A ----------------
def dragon(c, T, A):
    m = c.m; t1, t2, t3 = T[1], T[2], T[3]; g = G
    body, acc, dark = m.stone2(), m.primary(), m.stone()
    w = c.uni(0.85, 1.2); horn = c.pick(["back", "up", "ram"]); sd = c.pick([1, -1]); fin = c.chance(.5)
    ell((0, 0, g + .36), (.3, .2, .2), body, t1, rot=(0, -.2, 0))
    ell((-.14, 0, g + .3), (.2, .2, .19), body, t1)
    ell((.14, 0, g + .46), (.18, .17, .2), body, t1)
    ell((.15, 0, g + .3), (.22, .15, .12), acc, t1)
    limb((.2, 0, g + .5), (.34, 0, g + .74), .12, .09, body, t1)
    ell((.41, 0, g + .8), (.17, .12, .105), body, t1, rot=(0, .15, 0))
    ell((.55, 0, g + .77), (.11, .08, .065), body, t1)
    for s in (1, -1): ell((.61, s * .028, g + .79), (.015, .015, .015), dark, t1, seg=8)
    eyes_pair(A, t1, m, .45, .075, g + .85, .03)
    tips = []
    for s in (1, -1):
        b = (.37, s * .06, g + .88)
        if horn == "back": tp = (.18, s * .14, g + 1.0); limb(b, tp, .035, .006, acc, t1)
        elif horn == "up": tp = (.34, s * .1, g + 1.13); limb(b, tp, .035, .006, acc, t1)
        else:
            q = (.29, s * .13, g + .95); tp = (.36, s * .2, g + .84); limb(b, q, .038, .026, acc, t1); limb(q, tp, .026, .006, acc, t1)
        tips.append((s, tp))
        ell((.36, s * .1, g + .85), (.05, .02, .07), body, t1, rot=(0, 0, s * .5))  # cheek fin
    for s, (x, y, z) in tips: limb((x, y, z), (x, y, z), .0, .0, acc, t1) if False else None
    for (x, z, sz) in ((.22, .66, .04), (.1, .55, .045), (0, .52, .045), (-.12, .5, .045), (-.24, .44, .04)):
        cone(sz, .1, (x, 0, g + z + .03), acc, t1, verts=6, r2=0.0)
    for x in (.17, -.14):
        for s in (1, -1):
            limb((x, s * .14, g + .25), (x + .03, s * .15, g + .05), .09, .07, body, t1)
            ell((x + .07, s * .15, g + .04), (.11, .07, .04), body, t1)
    pts = []
    for i in range(9):
        t = i / 8
        pts.append(((-.28 - .3 * t), sd * .42 * math.sin(t * 1.9), g + .17 * (1 - t) + .07, .085 * (1 - t) + .022))
    for p in pts: sphere(p[3], p[:3], body, t1, seg=12)
    ell((pts[-1][0] - .04, pts[-1][1] + sd * .03, pts[-1][2]), (.07, .09, .02), acc, t1, rot=(0, 0, .5))
    for s in (1, -1):
        S = V(0, s * .13, g + .55); E = V(-.05, s * .3 * w, g + .9 + .1 * w)
        T1 = V(-.1, s * .72 * w, g + 1.08 + .06 * w); T2 = V(-.32, s * .6 * w, g + .78); T3 = V(-.34, s * .4 * w, g + .6); R = V(-.2, s * .13, g + .5)
        limb(S, E, .035, .028, body, t1); limb(E, T1, .028, .01, body, t1)
        M12 = (T1 + T2) / 2 + V(.05, -s * .06, .0); M23 = (T2 + T3) / 2 + V(.05, -s * .04, .0)
        poly([S, E, T1, M12, T2, M23, T3, R], m.secondary(), t1)
        limb(E, T2, .016, .008, body, t1); limb(E, T3, .016, .008, body, t1)
        # t2 gold
        limb(T1 + V(0, 0, 0), T1 + (T1 - E).normalized() * .05, .02, .004, m.metal(), t2)
        limb(S, E, .04, .033, m.metal(), t2) if False else None
        # t3 grown outer wing
        T4 = V(-.1, s * 1.05 * w, g + 1.2 + .06 * w); T5 = V(-.38, s * .95 * w, g + .98)
        limb(T1, T4, .022, .008, body, t3); limb(T1, T5, .016, .008, body, t3)
        poly([T1, T4, T5, T2], m.secondary(), t3)
        gem_mesh(.035, tuple(T1), m.gem(), t3, stretch=1.4)
    for s, tp in tips: cone(.024, .06, (tp[0], tp[1], tp[2]), m.metal(), t2, verts=8, r2=0.0)
    ell((.22, 0, g + .42), (.1, .17, .17), m.metal(), t2)
    gem_mesh(.05, (.31, 0, g + .42), m.gem(), t2)
    for i in range(3): ell((.1 - .1 * i, 0, g + .24), (.025, .17 + .01 * i, .1), m.metal(), t2)
    ell((pts[-1][0] - .04, pts[-1][1], pts[-1][2] + .0), (.05, .06, .025), m.metal(), t2)
    A.update(head=V(.41, 0, g + .8), hs=.15, neck=(V(.27, 0, g + .6), .13), mid=g + .55, rad=.75, top=g + 1.0)

def owl(c, T, A):
    m = c.m; t1, t2, t3 = T[1], T[2], T[3]; g = G
    body, acc, dark, sec = m.stone2(), m.primary(), m.stone(), m.secondary()
    tuft = c.uni(.07, .2); er = c.uni(.075, .1)
    cyl(.05, .6, (0, 0, g + .04), dark, t1, verts=10, rot=(PI / 2, 0, .25))
    ell((0, 0, g + .4), (.22, .2, .3), body, t1)
    ell((.12, 0, g + .38), (.13, .15, .22), acc, t1)
    ell((.02, 0, g + .78), (.17, .22, .16), body, t1)
    for s in (1, -1):
        cyl(.085, .02, (.17, s * .09, g + .8), sec, t1, verts=16, rot=(0, PI / 2, 0), bevel=0)
        ell((.185, s * .09, g + .8), (.05, .05, .05), acc, t1, seg=12)
        ell((.225, s * .09, g + .8), (.022, .022, .022), dark, t1, seg=8)
        A["eyes"].append(((.19, s * .09, g + .8), .05))
        limb((0, s * .13, g + .9), (-.03, s * .17, g + .9 + tuft), .045, .006, dark, t1)
        blade((-.02, s * .2, g + .62), (-.12, s * .23, g + .12), .09, .03, sec, t1, up=(0, 1, 0))
        for k in range(3): limb((.06, s * .07, g + .14), (.15, s * (.07 + (k - 1) * .03), g + .09), .02, .008, acc, t1)
    limb((.2, 0, g + .78), (.29, 0, g + .7), .045, .005, acc, t1)
    blade((-.18, 0, g + .25), (-.3, 0, g + .04), .07, .025, body, t1, up=(0, 1, 0))
    for j in range(3):
        for k in range(4 - (j == 2)):
            ell((.2 - .012 * j, (k - 1.5 + .5 * (j == 2)) * .075, g + .55 - .08 * j), (.03, .05, .04), sec, t1, seg=8)
    for s in (1, -1):
        torus(.08, .01, (.19, s * .09, g + .8), m.metal(), t2, rot=(0, PI / 2, 0), seg=24, minor=8)
        limb((.0, s * .13, g + .9 + tuft), (-.03, s * .17, g + .9 + tuft), 0, 0, m.metal(), t2) if False else None
        for k in range(3): cone(.014, .04, (.16, s * (.07 + (k - 1) * .03), g + .09), m.metal(), t2, verts=6, r2=0)
        # t3 flared wings
        for k in range(5):
            phi = math.radians(10 + k * 16); L = .42 + .06 * (k % 2)
            d = V(-.25, s * math.cos(phi), math.sin(phi)).normalized()
            st = V(-.0, s * .2, g + .6)
            blade(st + d * .05, st + d * L, .06, .016, acc if k % 2 else sec, t3, up=(1, 0, 0))
            if k == 4: gem_mesh(.03, tuple(st + d * L), m.gem(), t3)
    limb((.2, 0, g + .78), (.29, 0, g + .7), .05, .005, m.metal(), t2) if False else None
    cone(.03, .07, (.265, 0, g + .725), m.metal(), t2, verts=8, r2=0, rot=(0, PI / 2 + .6, 0))
    gem_mesh(.035, (.13, 0, g + .93), m.gem(), t2)
    A.update(head=V(0, 0, g + .78), hs=.17, neck=(V(.04, 0, g + .66), .15), mid=g + .5, rad=.6, top=g + 1.0)

def fox(c, T, A):
    m = c.m; t1, t2, t3 = T[1], T[2], T[3]; g = G
    body, acc, dark, sec = m.stone2(), m.primary(), m.stone(), m.secondary()
    ear = c.uni(.2, .3); sn = c.uni(.16, .24); sd = c.pick([1, -1])
    ell((-.12, 0, g + .2), (.22, .2, .2), body, t1)
    ell((.05, 0, g + .43), (.16, .15, .27), body, t1, rot=(0, .25, 0))
    ell((.12, 0, g + .4), (.1, .12, .2), acc, t1)
    limb((.08, 0, g + .6), (.13, 0, g + .75), .1, .08, body, t1)
    ell((.14, 0, g + .8), (.14, .12, .1), body, t1)
    limb((.22, 0, g + .81), (.22 + sn, 0, g + .75), .075, .02, body, t1)
    ell((.22 + sn, 0, g + .75), (.03, .03, .025), dark, t1, seg=8)
    eyes_pair(A, t1, m, .24, .075, g + .85, .026)
    for s in (1, -1):
        limb((.1, s * .07, g + .87), (.07, s * .1, g + .87 + ear), .06, .006, body, t1)
        limb((.11, s * .07, g + .88), (.09, s * .095, g + .87 + ear * .75), .035, .006, dark, t1)
        blade((.17, s * .1, g + .76), (.1, s * .2, g + .7), .04, .02, acc, t1, up=(0, 0, 1))
        limb((.12, s * .08, g + .55), (.15, s * .08, g + .04), .06, .04, body, t1)
        ell((.2, s * .08, g + .035), (.08, .05, .035), dark, t1)
        ell((-.1, s * .17, g + .08), (.12, .06, .08), body, t1)
    def tailchain(pts, rads, mat, tt, tipmat=None):
        for k, (p, rr) in enumerate(zip(pts, rads)): ell(p, (rr * 1.25, rr, rr), mat, tt, seg=12)
    tp = [(-.25, 0, g + .13), (-.4, sd * .1, g + .15), (-.46, sd * .27, g + .17), (-.37, sd * .43, g + .18), (-.2, sd * .5, g + .17), (-.03, sd * .47, g + .14)]
    tr = [.06, .09, .11, .11, .09, .06]
    tailchain(tp, tr, body, t1)
    ell(tp[-1], (.07, .06, .06), acc, t1)
    tail_tip = tp[-1]
    torus(.09, .018, (.1, 0, g + .66), m.metal(), t2, rot=(-.5, 0, 0), seg=24, minor=8)
    gem_mesh(.035, (.19, 0, g + .66), m.gem(), t2)
    for s in (1, -1): cone(.03, .07, (.07, s * .1, g + .87 + ear), m.metal(), t2, verts=8, r2=0)
    ell((tail_tip[0] + .03, tail_tip[1], tail_tip[2]), (.045, .1, .1), m.metal(), t2, seg=10)
    for k in (0, 1):
        q = [(-.25, 0, g + .2), (-.42, -sd * (.08 + .1 * k), g + .35 + .12 * k), (-.5, -sd * (.16 + .15 * k), g + .58 + .12 * k), (-.45, -sd * (.2 + .2 * k), g + .8 + .1 * k)]
        tailchain(q, [.07, .09, .08, .06], body, t3)
        ell(q[-1], (.07, .06, .1), m.glow(), t3); gem_mesh(.03, (q[-1][0], q[-1][1], q[-1][2] + .1), m.gem(), t3)
    A.update(head=V(.14, 0, g + .8), hs=.14, neck=(V(.1, 0, g + .66), .1), mid=g + .5, rad=.62, top=g + 1.1)

def whale(c, T, A):
    m = c.m; t1, t2, t3 = T[1], T[2], T[3]; g = G
    body, acc, dark, sec = m.stone2(), m.primary(), m.stone(), m.secondary()
    curl = c.uni(.85, 1.15)
    ell((0, 0, g + .05), (.55, .45, .07), sec, t1)
    for i in range(7):
        a = i * 2 * PI / 7 + .3; ell((.5 * math.cos(a), .4 * math.sin(a), g + .08), (.1, .06, .07), sec, t1, rot=(0, 0, a))
    ell((0, 0, g + .4), (.52, .22, .26), body, t1)
    ell((.3, 0, g + .42), (.3, .22, .25), body, t1)
    ell((.2, 0, g + .3), (.42, .2, .15), acc, t1)
    pts = [((-.4, 0, g + .38), .16), ((-.58, 0, g + .5), .12), ((-.68, 0, g + .72 * curl), .085), ((-.6, 0, g + .95 * curl), .06)]
    for i in range(3): limb(pts[i][0], pts[i + 1][0], pts[i][1], pts[i + 1][1], body, t1)
    for p, r in pts[1:]: sphere(r, p, body, t1, seg=12)
    fl = V(pts[-1][0]) + V(.0, 0, .05)
    for s in (1, -1):
        blade(fl, fl + V(-.08, s * .3, .08), .12, .03, body, t1, up=(1, 0, .2))
        blade((.15, s * .2, g + .3), (.05, s * .42, g + .14), .075, .02, body, t1, up=(0, 0, 1))
        limb((.55, s * .1, g + .38), (.25, s * .2, g + .35), .012, .012, dark, t1)
    eyes_pair(A, t1, m, .42, .2, g + .48, .03)
    cone(.03, .04, (.25, 0, g + .67), dark, t1, verts=8, r2=.015)
    for s in (1, -1):
        blade(fl + V(-.07, s * .24, .07), fl + V(-.1, s * .34, .1), .06, .035, m.metal(), t2, up=(1, 0, .2))
        ell((.42, s * .2, g + .48), (.045, .014, .045), m.metal(), t2, rot=(0, 0, 0)) if False else None
    for x in (.3, .08, -.14, -.34):
        ell((x, 0, g + .64 - .0 * x), (.07, .12, .035), m.metal(), t2)
    for s in (1, -1):
        for x in (.2, -.1): gem_mesh(.03, (x, s * .21, g + .5), m.gem(), t2)
    # t3 spout and dorsal glow fins
    for i in range(9):
        t = i / 8; p = (.25 + .22 * t, 0, g + .72 + .28 * math.sin(t * PI * .9 + .1) + .0)
        ell(p, (.035,) * 3, m.glass(.6), T[3], seg=10)
    for x in (.2, -.05, -.3): blade((x, 0, g + .66), (x - .08, 0, g + .82), .04, .015, m.glow(), T[3], up=(0, 1, 0))
    A.update(head=V(.3, 0, g + .65), hs=.18, neck=None, mid=g + .5, rad=.9, top=g + 1.1)

def phoenix(c, T, A):
    m = c.m; t1, t2, t3 = T[1], T[2], T[3]; g = G
    body, acc, dark, sec = m.stone2(), m.primary(), m.stone(), m.secondary()
    ell((0, 0, g + .05), (.3, .25, .07), dark, t1)
    ell((0, 0, g + .42), (.17, .15, .25), body, t1, rot=(0, .1, 0))
    ell((.1, 0, g + .46), (.12, .12, .2), acc, t1)
    limb((.1, 0, g + .6), (.14, 0, g + .78), .075, .055, body, t1)
    ell((.17, 0, g + .85), (.09, .08, .08), body, t1)
    limb((.24, 0, g + .85), (.34, 0, g + .8), .035, .004, acc, t1)
    eyes_pair(A, t1, m, .21, .055, g + .88, .022)
    for k in range(3): blade((.14, 0, g + .92), (.05 - .05 * k, (k - 1) * .05, g + 1.08 + .04 * (k == 1)), .03, .012, sec, t1, up=(0, 1, 0))
    for s in (1, -1):
        limb((0, s * .07, g + .2), (.02, s * .08, g + .08), .035, .025, acc, t1)
        for k in range(3): limb((.02, s * .08, g + .08), (.1, s * (.08 + (k - 1) * .03), g + .06), .02, .008, acc, t1)
        for k in range(5):
            phi = math.radians(12 + k * 15); L = .4 + .05 * math.sin(k * 1.7)
            d = V(-.3, s * math.cos(phi), math.sin(phi)).normalized(); st = V(0, s * .13, g + .55)
            blade(st + d * .04, st + d * L, .06, .014, acc if k % 2 else sec, t1, up=(1, 0, 0))
            blade(st + d * L * .8, st + d * (L + .08), .03, .014, m.metal(), t2, up=(1, 0, 0))
            d2 = V(-.35, s * math.cos(phi + .2), math.sin(phi + .2)).normalized()
            blade(st + d2 * .1, st + d2 * (L + .22), .05, .012, m.glow(), t3, up=(1, 0, 0))
        torus(.04, .01, (.02, s * .08, g + .1), m.metal(), t2, seg=16, minor=6)
    for k in range(5):
        y = (k - 2) * .1
        blade((-.12, 0, g + .3), (-.55 - .03 * abs(k - 2), y * 1.6, g + .1 + .03 * abs(k - 2)), .045, .014, acc if k % 2 else sec, t1, up=(0, 1, 0))
    for k in range(4):
        y = (k - 1.5) * .12
        blade((-.12, 0, g + .3), (-.8 + .04 * abs(k - 1.5), y * 2.2, g + .06), .04, .012, m.glow(), t3, up=(0, 1, 0))
    ell((.19, 0, g + .46), (.06, .1, .13), m.metal(), t2)
    gem_mesh(.035, (.25, 0, g + .46), m.gem(), t2)
    cone(.022, .06, (.3, 0, g + .82), m.metal(), t2, verts=8, r2=0, rot=(0, PI / 2 + .5, 0))
    A.update(head=V(.17, 0, g + .85), hs=.09, neck=(V(.12, 0, g + .66), .1), mid=g + .55, rad=.62, top=g + 1.1)

def golem(c, T, A):
    m = c.m; t1, t2, t3 = T[1], T[2], T[3]; g = G
    body, acc, dark, sec, moss = m.stone2(), m.primary(), m.stone(), m.secondary(), m.cloth()
    arm = c.uni(.85, 1.15); hs = c.pick(["box", "round", "horn"])
    for s in (1, -1):
        box((.2, .17, .28), (0, s * .14, g + .14), body, t1, bevel=.025)
        box((.28, .2, .08), (.03, s * .14, g + .04), dark, t1, bevel=.02)
        box((.2, .2, .36 * arm), (0, s * .3, g + .6 - .04 * arm), body, t1, bevel=.03, rot=(s * .08, 0, 0))
        box((.26, .26, .2), (.03, s * .32, g + .4 - .14 * (arm - 1)), body, t1, bevel=.04)
        ell((0, s * .27, g + .78), (.15, .13, .11), dark, t1)
    box((.34, .4, .38), (0, 0, g + .5), body, t1, bevel=.04)
    box((.3, .34, .14), (0, 0, g + .31), dark, t1, bevel=.03)
    if hs == "box": box((.22, .24, .18), (.04, 0, g + .85), body, t1, bevel=.035)
    elif hs == "round": ell((.04, 0, g + .85), (.13, .14, .11), body, t1)
    else:
        box((.22, .24, .17), (.04, 0, g + .85), body, t1, bevel=.035)
        for s in (1, -1): limb((.04, s * .1, g + .93), (-.02, s * .17, g + 1.08), .04, .008, acc, t1)
    box((.1, .26, .05), (.14, 0, g + .88), dark, t1, bevel=.015)
    for s in (1, -1):
        box((.025, .06, .03), (.16, s * .06, g + .84), dark, t1, bevel=.005)
        A["eyes"].append(((.165, s * .06, g + .84), .03))
    gem_mesh(.06, (.2, 0, g + .55), m.gem(), t1, stretch=1.3)
    for i in range(c.pick([2, 3, 4])):
        a = c.uni(0, 2 * PI); r = c.uni(.1, .3)
        ell((.0 + r * math.cos(a) * .4, r * math.sin(a), g + .7 + .17 * (abs(r) < .2) * 0), (.07, .06, .04), moss, t1, seg=8)
    for p in ((-.1, .14, g + .95), (.0, -.35, g + .88), (.02, .28, g + .9)): ell(p, (.08, .07, .05), moss, t1, seg=10)
    for i in range(3): cone(.04, .12, (-.15 - .02 * i, (i - 1) * .12, g + .72 + .0), body, t1, verts=5, r2=0)
    for s in (1, -1):
        cyl(.15, .035, (0, s * .27, g + .86), m.metal(), t2, verts=16, bevel=.008)
        for j in (0, 1): box((.215, .215, .035), (.03, s * .32, g + .33 - .02 + .01 * j), m.metal(), t2, bevel=.01)
    box((.37, .43, .05), (0, 0, g + .36), m.metal(), t2, bevel=.015)
    box((.05, .12, .06), (.19, 0, g + .36), m.metal(), t2, bevel=.01)
    box((.23, .25, .035), (.04, 0, g + .93 + (hs == "round") * .0), m.metal(), t2, bevel=.01) if hs != "round" else torus(.12, .015, (.04, 0, g + .92), m.metal(), t2)
    for i, (x, y, z) in enumerate(((.17, .1, g + .6), (.17, -.1, g + .46), (.17, .12, g + .45), (.17, -.12, g + .62))):
        rune(11 + i * 5, .045, (x, y, z), m.glow(), t3, rot=(0, PI / 2, 0))
    for s in (1, -1):
        gem_mesh(.07, (0, s * .27, g + .98), m.gem(1.6), t3, stretch=2.0)
        gem_mesh(.045, (-.05, s * .33, g + .93), m.gem(1.6), t3, stretch=1.8, rot=(.0, .0, 0))
        for k in range(3): box((.02, .05, .02), (.1, s * .14, g + .15 + .05 * k), m.glow(), t3, bevel=0)
    A.update(head=V(.04, 0, g + .85), hs=.14, neck=(V(.0, 0, g + .7), .17), mid=g + .55, rad=.65, top=g + 1.0)

def tortoise(c, T, A):
    m = c.m; t1, t2, t3 = T[1], T[2], T[3]; g = G
    body, acc, dark, sec, moss = m.stone2(), m.primary(), m.stone(), m.secondary(), m.cloth()
    H = c.uni(.22, .3)
    ell((0, 0, g + .2), (.4, .33, .1), sec, t1)
    ell((0, 0, g + .24), (.42, .34, H), body, t1)
    def top(x, y): return g + .24 + H * math.sqrt(max(0, 1 - (x / .42) ** 2 - (y / .34) ** 2))
    ell((0, 0, top(0, 0) - .005), (.13, .11, .035), acc, t1)
    for i in range(7):
        a = i * 2 * PI / 7; x, y = .26 * math.cos(a), .21 * math.sin(a)
        ell((x, y, top(x, y) - .01), (.1, .09, .03), acc, t1, rot=(0, 0, a))
    limb((.34, 0, g + .22), (.5, 0, g + .3), .085, .07, body, t1)
    ell((.58, 0, g + .33), (.11, .08, .075), body, t1)
    eyes_pair(A, t1, m, .63, .05, g + .37, .022)
    for sx in (1, -1):
        for s in (1, -1):
            ell((sx * .25 + .05, s * .26, g + .1), (.11, .09, .1), body, t1)
            ell((sx * .25 + .09, s * .27, g + .035), (.09, .07, .035), dark, t1)
    cone(.05, .14, (-.46, 0, g + .17), body, t1, verts=8, r2=0, rot=(0, -PI / 2, 0))
    # garden
    for (x, y, h) in ((-.08, .12, .12), (.1, -.1, .09)):
        z = top(x, y)
        limb((x, y, z - .01), (x, y, z + h), .02, .015, dark, t1)
        ell((x, y, z + h + .05), (.07, .07, .07), moss, t1, seg=10)
    for (x, y) in ((.15, .1), (-.2, -.08), (.0, .18), (-.05, -.18)): ell((x, y, top(x, y) + .01), (.045, .045, .04), moss, t1, seg=8)
    cyl(.012, .05, (.08, .05, top(.08, .05) + .02), m.cloth(), t1, verts=6, bevel=0)
    ell((.08, .05, top(.08, .05) + .05), (.035, .035, .02), acc, t1, seg=8)
    for i in range(5):
        a = c.uni(0, 2 * PI); r = c.uni(.1, .26); x, y = r * math.cos(a), r * .8 * math.sin(a)
        gem_mesh(.016, (x, y, top(x, y) + .035), m.gem(.6), t1, stretch=1.0)
    ring_ell(.43, .35, .022, (0, 0, g + .24), m.metal(), t2)
    ring_ell(.2, .17, .014, (0, 0, top(0, 0) - .06), m.metal(), t2)
    # tiny gold pavilion on the shell
    cyl(.05, .07, (-.05, -.0, top(-.05, 0) + .035), body, t2, verts=8, bevel=.005)
    cone(.085, .07, (-.05, 0, top(-.05, 0) + .105), m.metal(), t2, verts=8, r2=0)
    for (x, y) in ((.2, .0), (-.2, .05)): gem_mesh(.03, (x, y, top(x, y) + .06), m.gem(), t2)
    for s in (1, -1):
        limb((-.1, s * .2, top(-.1, s * .2)), (-.1, s * .2, top(-.1, s * .2) + .22), .02, .015, dark, t3)
        ell((-.1, s * .2, top(-.1, s * .2) + .27), (.11, .11, .1), moss, t3, seg=10)
        for i in range(4): gem_mesh(.025, (-.1 + .09 * math.cos(i * 1.6), s * .2 + .09 * math.sin(i * 1.6), top(-.1, s * .2) + .3 + .02 * i), m.gem(1.5), t3, stretch=1.0)
    for i, (x, y, h) in enumerate(((.1, .0, .3), (.0, .06, .22), (.18, -.08, .2))):
        gem_mesh(.05, (x, y, top(x, y) + h * .6), m.gem(1.8), t3, stretch=2.5, rot=(0, .15 * i, .2 * i))
    cyl(.01, .1, (.3, .15, top(.3, .15) + .1), m.metal(), t3, verts=6, bevel=0)
    ell((.3, .15, top(.3, .15) + .16), (.03, .03, .035), m.glow(2), t3, seg=8)
    A.update(head=V(.58, 0, g + .33), hs=.1, neck=(V(.42, 0, g + .26), .1), mid=g + .4, rad=.7, top=g + .75)

def stag(c, T, A):
    m = c.m; t1, t2, t3 = T[1], T[2], T[3]; g = G
    body, acc, dark, sec = m.stone2(), m.primary(), m.stone(), m.secondary()
    tines = c.pick([2, 3]); beam = c.uni(.9, 1.15)
    ell((0, 0, g + .5), (.3, .14, .15), body, t1)
    ell((.2, 0, g + .55), (.14, .13, .17), body, t1)
    ell((.15, 0, g + .45), (.2, .1, .07), acc, t1)
    limb((.22, 0, g + .6), (.34, 0, g + .85), .08, .055, body, t1)
    ell((.38, 0, g + .9), (.095, .065, .065), body, t1, rot=(0, .4, 0))
    ell((.47, 0, g + .86), (.07, .045, .04), body, t1, rot=(0, .3, 0))
    ell((.53, 0, g + .85), (.02, .025, .02), dark, t1, seg=8)
    eyes_pair(A, t1, m, .4, .06, g + .93, .022)
    ell((-.3, 0, g + .55), (.05, .035, .06), acc, t1, seg=8)
    for s in (1, -1):
        blade((.33, s * .06, g + .96), (.28, s * .18, g + 1.02), .04, .014, body, t1, up=(0, 0, 1))
        for x, back in ((.2, 0), (-.2, 1)):
            limb((x, s * .09, g + .5), (x - .02 * back, s * .09, g + .05), .07, .035, body, t1)
            ell((x - .02 * back + .02, s * .09, g + .03), (.04, .03, .03), dark, t1, seg=8)
    ants = []
    for s in (1, -1):
        b = V(.34, s * .04, g + .98); p1 = V(.28, s * .08, g + .98 + .2 * beam); p2 = V(.22, s * .12, g + .98 + .38 * beam)
        limb(b, p1, .028, .022, acc, t1); limb(p1, p2, .022, .012, acc, t1)
        limb(p1, p1 + V(.1, s * .02, .08), .016, .005, acc, t1)
        if tines == 3: limb(p2, p2 + V(.08, s * .06, .06), .012, .005, acc, t1)
        ants.append((s, b, p1, p2))
        # t2 gold caps
        cone(.02, .05, tuple(p1 + V(.1, s * .02, .08)), m.metal(), t2, verts=8, r2=0)
        torus(.026, .008, tuple(b + V(0, 0, .02)), m.metal(), t2, seg=16, minor=6)
        # t3 grown glowing antlers
        p3 = p2 + V(-.04, s * .1, .22); limb(p2, p3, .012, .006, acc, t3)
        for q in (p3, p2 + V(.14, s * .1, .12), p1 + V(-.08, s * .16, .08)):
            limb(p2 if q is not p1 + V(-.08, s * .16, .08) else p1, q, .01, .005, acc, t3)
            gem_mesh(.03, tuple(q), m.gem(1.8), t3, stretch=1.5)
        gem_mesh(.03, tuple(p1 + V(.1, s * .02, .08)), m.gem(1.8), t3, stretch=1.5)
        limb(p2, p2 + V(-.1, s * .05, .12), .012, .006, acc, t3)
        limb(p2, p2 + V(-.06, s * .18, -.0), .012, .006, acc, t3)
    torus(.1, .018, (.28, 0, g + .76), m.metal(), t2, rot=(0, -.45, 0), seg=24, minor=8)
    gem_mesh(.035, (.34, 0, g + .75), m.gem(), t2)
    for x in (.2, -.2):
        for s in (1, -1): ell((x + (x < 0) * -.02 + .02, s * .09, g + .03), (.045, .035, .02), m.metal(), t2, seg=8)
    ell((.12, 0, g + .46), (.16, .12, .03), m.metal(), t2) if False else None
    A.update(head=V(.38, 0, g + .98), hs=.1, neck=(V(.28, 0, g + .75), .1), mid=g + .7, rad=.65, top=g + 1.2)

def wolf(c, T, A):
    m = c.m; t1, t2, t3 = T[1], T[2], T[3]; g = G
    body, acc, dark, sec = m.stone2(), m.primary(), m.stone(), m.secondary()
    sn = c.uni(.18, .26); sd = c.pick([1, -1])
    ell((-.15, 0, g + .22), (.24, .2, .2), body, t1)
    ell((.02, 0, g + .45), (.17, .15, .28), body, t1, rot=(0, .35, 0))
    ell((.1, 0, g + .42), (.1, .12, .2), acc, t1)
    limb((.1, 0, g + .6), (.2, 0, g + .85), .11, .08, body, t1)
    for i in range(7):
        a = i * 2 * PI / 7
        blade((.14, 0, g + .75), (.14 + .12 * math.cos(a) * .6 - .02, .17 * math.sin(a), g + .75 + .1 * math.cos(a) * .0 - .06 + .05 * math.cos(a * 2)), .06, .03, body, t1, up=(0, 0, 1))
    ell((.25, 0, g + .96), (.12, .095, .09), body, t1, rot=(0, -.5, 0))
    limb((.3, 0, g + 1.0), (.3 + sn * .75, 0, g + 1.0 + sn * .75), .065, .02, body, t1)
    ell((.3 + sn * .75, 0, g + 1.0 + sn * .75 + .01), (.03, .03, .025), dark, t1, seg=8)
    eyes_pair(A, t1, m, .3, .06, g + 1.0, .02)
    for s in (1, -1):
        limb((.22, s * .06, g + 1.02), (.15, s * .1, g + 1.2), .045, .006, body, t1)
        limb((.1, s * .09, g + .55), (.16, s * .09, g + .04), .07, .045, body, t1)
        ell((.21, s * .09, g + .035), (.09, .05, .035), dark, t1)
        ell((-.18, s * .18, g + .06), (.15, .07, .06), body, t1)
    pts = []
    for i in range(8):
        t = i / 7; p = (-.35 - .25 * t, sd * .18 * math.sin(t * 2.4), g + .08 + .17 * t * (1 - .0 * t)); rr = .07 + .04 * math.sin(t * PI) ; pts.append((p, rr))
        ell(p, (rr * 1.2, rr, rr), body, t1, seg=12)
    ell(pts[-1][0], (.07, .06, .06), acc, t1)
    torus(.13, .02, (.15, 0, g + .76), m.metal(), t2, rot=(0, -.6, 0), seg=24, minor=8)
    for s in (1, -1):
        torus(.05, .012, (.1, s * .09, g + .2), m.metal(), t2, seg=16, minor=6)
        cone(.025, .07, (.15, s * .1, g + 1.22), m.metal(), t2, verts=8, r2=0)
    gem_mesh(.04, (.27, 0, g + .72), m.gem(), t2)
    # t3 moon disc behind the head and glowing ruff spikes
    cyl(.26, .03, (-.12, -.0, g + 1.12), m.glow(1.0), t3, verts=32, rot=(PI / 2, 0, math.radians(-55)) if False else (PI / 2, 0, 0), bevel=0)
    for i in range(6):
        a = i * PI / 5 - PI * .1
        blade((.14, 0, g + .75), (.14 + .22 * math.cos(a) * .3 - .02, .27 * math.sin(a + .0) * 1.0, g + .78 + .12 * math.cos(a)), .045, .02, m.glow(), t3, up=(0, 0, 1))
    A.update(head=V(.25, 0, g + .96), hs=.12, neck=None, mid=g + .65, rad=.65, top=g + 1.35)

def serpent(c, T, A):
    m = c.m; t1, t2, t3 = T[1], T[2], T[3]; g = G
    body, acc, dark, sec = m.stone2(), m.primary(), m.stone(), m.secondary()
    hood = c.chance(.55); turns = c.uni(2.0, 2.6); R0 = c.uni(.34, .4)
    N = 80; pts = []
    for i in range(N):
        t = i / (N - 1)
        ang = 2 * PI * turns * (t - 1) + (0 if True else 0)
        rad = R0 - .17 * t
        r = .03 + .07 * min(1, t * 4) + .0
        pts.append((V(rad * math.cos(ang), rad * math.sin(ang), g + .09 + .36 * t), r))
    end = pts[-1][0]
    K = 22
    for j in range(1, K + 1):
        u = j / K; sm = u * u * (3 - 2 * u)
        x = end.x + (.06 - end.x) * sm + .05 * math.sin(u * PI)
        y = end.y * (1 - sm)
        z = end.z + (g + .86 - end.z) * u
        pts.append((V(x, y, z), .085 - .015 * u))
    for k, (p, r) in enumerate(pts):
        sphere(r, tuple(p), body, t1, seg=12)
        if k % 6 == 3 and k > 8: ell(tuple(p + V(0, 0, r * .75)), (r * .7, r * .7, r * .35), acc, t1, seg=8)
    H = pts[-1][0]
    ell(tuple(H + V(.07, 0, .05)), (.13, .09, .07), body, t1, rot=(0, .2, 0))
    ell(tuple(H + V(.17, 0, .03)), (.07, .06, .045), body, t1)
    eyes_pair(A, t1, m, H.x + .1, .065, H.z + .09, .025)
    limb(tuple(H + V(.22, 0, .02)), tuple(H + V(.32, 0, .0)), .006, .004, sec, t1)
    if hood:
        for s in (1, -1): ell(tuple(H + V(-.05, s * .09, -.1)), (.04, .13, .2), body, t1, rot=(0, 0, s * .2))
        ell(tuple(H + V(-.06, 0, -.09)), (.04, .1, .17), acc, t1)
    else:
        for s in (1, -1): limb(tuple(H + V(.02, s * .06, .1)), tuple(H + V(-.12, s * .12, .22)), .035, .006, acc, t1)
    for k, (p, r) in enumerate(pts):
        if k % 10 == 5 and k > 10: torus(r * 1.0, .015, tuple(p), m.metal(), t2, rot=(0, 0, 0), seg=16, minor=6) if False else None
    for k in range(10, len(pts) - 6, 8):
        p, r = pts[k]
        ell(tuple(p), (r * 1.08, r * 1.08, r * 1.08), m.metal(), t2, seg=10)
    ell(tuple(H + V(-.05, 0, -.17)), (.045, .12, .04), m.metal(), t2)
    gem_mesh(.04, tuple(H + V(.08, 0, .13)), m.gem(), t2, stretch=1.3)
    if hood:
        for s in (1, -1): ell(tuple(H + V(-.08, s * .14, -.12)), (.025, .06, .12), m.metal(), t2, rot=(0, 0, s * .2))
    for k in range(6, len(pts), 5):
        p, r = pts[k]
        gem_mesh(.03, tuple(p + V(0, 0, r + .015)), m.gem(1.5), t3, stretch=1.4)
    for i in range(7):
        a = (i - 3) * .3
        blade(tuple(H + V(-.03, 0, .09)), tuple(H + V(-.14 - .02 * abs(i - 3), (i - 3) * .06, .2 + .06 * math.cos(a))), .035, .012, m.glow(), t3, up=(1, 0, 0))
    A.update(head=H + V(.07, 0, .05), hs=.1, neck=None, mid=g + .5, rad=.62, top=g + 1.0)

def griffin(c, T, A):
    m = c.m; t1, t2, t3 = T[1], T[2], T[3]; g = G
    body, acc, dark, sec = m.stone2(), m.primary(), m.stone(), m.secondary()
    ws = c.uni(.9, 1.15)
    ell((-.08, 0, g + .38), (.3, .16, .16), body, t1)
    ell((-.22, 0, g + .35), (.17, .17, .17), body, t1)
    ell((.17, 0, g + .46), (.15, .16, .19), body, t1)
    ell((.12, 0, g + .35), (.22, .12, .08), acc, t1)
    limb((.2, 0, g + .5), (.28, 0, g + .75), .1, .07, body, t1)
    for i in range(7):
        a = i * 2 * PI / 7; ell((.23 + .06 * math.cos(a), .12 * math.sin(a), g + .66 + .02 * math.cos(a)), (.05, .05, .07), acc, t1, seg=8)
    ell((.32, 0, g + .83), (.12, .095, .1), body, t1)
    limb((.39, 0, g + .85), (.52, 0, g + .76), .065, .008, acc, t1)
    eyes_pair(A, t1, m, .38, .07, g + .9, .024)
    for s in (1, -1):
        limb((.28, s * .05, g + .9), (.21, s * .07, g + 1.07), .035, .006, body, t1)
        limb((.2, s * .1, g + .4), (.28, s * .1, g + .06), .06, .04, body, t1)
        ell((.31, s * .1, g + .04), (.09, .06, .035), dark, t1)
        for k in range(3): cone(.014, .05, (.4, s * (.1 + (k - 1) * .03), g + .045), dark, t1, verts=6, r2=0, rot=(0, PI / 2, 0))
        limb((-.22, s * .13, g + .3), (-.2, s * .13, g + .05), .09, .05, body, t1)
        ell((-.15, s * .13, g + .04), (.1, .06, .04), dark, t1)
        for k in range(5):
            phi = math.radians(8 + k * 16); L = (.35 + .05 * math.sin(k * 1.3)) * ws
            d = V(-.5, s * math.cos(phi), math.sin(phi) * 1.2).normalized(); st = V(.03, s * .13, g + .52)
            blade(st + d * .04, st + d * L, .06, .014, acc if k % 2 else sec, t1, up=(1, 0, 0))
            blade(st + d * L * .8, st + d * (L + .07), .03, .014, m.metal(), t2, up=(1, 0, 0))
            d2 = V(-.55, s * math.cos(phi + .25), math.sin(phi + .25) * 1.2).normalized()
            blade(st + d2 * .1, st + d2 * (L + .24), .055, .013, acc if k % 2 else sec, t3, up=(1, 0, 0))
            if k == 4: gem_mesh(.035, tuple(st + d2 * (L + .24)), m.gem(1.6), t3)
    tp = [(-.36 - .12 * t, 0, g + .3 + .25 * math.sin(t * 2.2)) for t in (0, .5, 1, 1.5, 2)]
    for i in range(4): limb(tp[i], tp[i + 1], .045 - .006 * i, .04 - .006 * i, body, t1)
    ell((tp[-1][0] - .03, 0, tp[-1][2] + .04), (.07, .06, .08), acc, t1)
    torus(.12, .02, (.26, 0, g + .68), m.metal(), t2, rot=(0, -.5, 0), seg=24, minor=8)
    cone(.04, .08, (.5, 0, g + .775), m.metal(), t2, verts=8, r2=0, rot=(0, PI / 2 + .9, 0)) if False else limb((.46, 0, g + .79), (.52, 0, g + .76), .06, .012, m.metal(), t2)
    for s in (1, -1):
        for k in range(3): cone(.017, .045, (.42, s * (.1 + (k - 1) * .03), g + .045), m.metal(), t2, verts=6, r2=0, rot=(0, PI / 2, 0))
    gem_mesh(.04, (.3, 0, g + .68), m.gem(), t2)
    A.update(head=V(.32, 0, g + .83), hs=.12, neck=None, mid=g + .6, rad=.7, top=g + 1.1)

def octopus(c, T, A):
    m = c.m; t1, t2, t3 = T[1], T[2], T[3]; g = G
    body, acc, dark, sec = m.stone2(), m.primary(), m.stone(), m.secondary()
    spin = c.pick([1, -1]); crest = c.chance(.5)
    ell((0, 0, g + .62), (.21, .2, .25), body, t1)
    ell((0, 0, g + .46), (.24, .23, .15), body, t1)
    ell((0, 0, g + .28), (.22, .21, .2), body, t1)
    for i in range(c.pick([5, 7, 9])):
        a = c.uni(-1.2, 1.2) + PI * c.pick([0, 1]); b = c.uni(.45, 1.2)
        ell((.2 * math.cos(b) * math.cos(a) * 1.03, .19 * math.cos(b) * math.sin(a) * 1.03, g + .62 + .25 * math.sin(b)), (.035, .035, .02), acc, t1, seg=8)
    eyes_pair(A, t1, m, .2, .1, g + .56, .045)
    ell((.19, 0, g + .46), (.06, .08, .04), dark, t1, seg=8)
    if crest: blade((0, 0, g + .85), (-.05, 0, g + 1.0), .1, .03, acc, t1, up=(0, 1, 0))
    def tent(a, rr, curl, tt):
        out = []
        for i in range(10):
            t = i / 9
            r = .14 + rr * math.sin(t * 1.25)
            ang = a + spin * (.5 * t + curl * t * t * .6)
            z = g + .08 + .5 * curl * t ** 1.8
            out.append((V(r * math.cos(ang), r * math.sin(ang), z), .1 * (1 - t) + .02))
        for p, r in out: sphere(r, tuple(p), body, tt, seg=10)
        return out
    TS = []
    for i in range(8):
        a = i * 2 * PI / 8 + .2; TS.append(tent(a, c.uni(.4, .52), c.uni(.6, 1.0), t1))
    for ts in TS:
        p, r = ts[3]; ell(tuple(p), (r * 1.1,) * 3, m.metal(), t2, seg=10)
        p, r = ts[6]; ell(tuple(p), (r * 1.2,) * 3, m.metal(), t2, seg=10)
    torus(.19, .02, (0, 0, g + .78), m.metal(), t2, rot=(.15, 0, 0), seg=28, minor=8)
    gem_mesh(.05, (.19, 0, g + .76), m.gem(), t2)
    for i, ts in enumerate(TS):
        p, r = ts[-1]
        ell(tuple(p + V(0, 0, .05)), (.04, .04, .04), m.glow(1.6), t3, seg=10)
        for k in range(2, 9, 2):
            q, rr = ts[k]; ell(tuple(q + V(0, 0, rr * .8)), (rr * .35,) * 3, acc, t3, seg=8)
    for i in range(4):
        a = i * PI / 2 + .6; q = V(.3 * math.cos(a), .3 * math.sin(a), g + .85)
        limb(V(.14 * math.cos(a), .14 * math.sin(a), g + .9), q + V(0, 0, .12), .035, .012, body, t3)
        ell(tuple(q + V(0, 0, .17)), (.05,) * 3, m.glass(.6), t3, seg=10)
    A.update(head=V(0, 0, g + .62), hs=.22, neck=None, mid=g + .55, rad=.6, top=g + .95)

BUILD = {n.lower(): f for n, f in zip(NOUNS, (dragon, owl, fox, whale, phoenix, golem, tortoise, stag, wolf, serpent, griffin, octopus))}

# ---------------- shared ornaments ----------------
def ornaments(c, T, A, ru, verts):
    m = c.m; g = G
    # t2: gold plinth band, plinth gems, collar
    cyl(ru * 1.03, .028, (0, 0, g - .02), m.metal(), T[2], verts=verts, bevel=.006)
    for i in range(4):
        a = i * PI / 2 + PI / 4
        gem_mesh(.03, ((ru + .005) * math.cos(a), (ru + .005) * math.sin(a), g - .02), m.gem(), T[2], stretch=1.2)
    # t3: glowing eyes + plinth runes
    for p, r in A["eyes"]: ell(p, (r * 1.25,) * 3, m.glow(2.2), T[3], seg=10)
    rune_ring(ru / .86 + .006, 10, .03, .035, m.glow(), T[3])
    # t4: orbiting gems and aura ring
    R, mid = min(A["rad"], .58), A["mid"]
    n = c.pick([5, 6]); ph = c.uni(0, 2 * PI)
    for i in range(n):
        a = ph + i * 2 * PI / n
        gem_mesh(c.uni(.032, .045), (R * math.cos(a), R * math.sin(a), mid + .1 * math.sin(a * 2 + ph)), m.gem(1.6), T[4], stretch=1.6, rot=(c.uni(0, 1), c.uni(0, 1), 0))
    torus(R, .006, (0, 0, mid), m.glow(2.0), T[4], rot=(.18, .1, 0), seg=64, minor=8)
    # t5: crown, halo, big gems
    h, hs = A["head"], A["hs"]
    zc = h.z + hs * .85 + .04
    torus(hs * .7, .014, (h.x, h.y, zc), m.metal(), T[5], seg=24, minor=8)
    for i in range(5):
        a = i * 2 * PI / 5; up = .03 if i % 2 == 0 else 0
        cone(.022, .09 + up, (h.x + hs * .7 * math.cos(a), h.y + hs * .7 * math.sin(a), zc + .05), m.metal(), T[5], verts=6, r2=0)
        gem_mesh(.016, (h.x + hs * .7 * math.cos(a), h.y + hs * .7 * math.sin(a), zc + .11 + up), m.gem(2.5), T[5], stretch=1.2)
    gem_mesh(.04, (h.x, h.y, zc + .07), m.gem(3.0), T[5], stretch=1.5)
    azl = math.radians(35) - YAWV[0]
    hc = (-math.cos(azl) * .3, -math.sin(azl) * .3, mid + .1)
    rot = (PI / 2, 0, azl - PI / 2)
    torus(.46, .018, hc, m.metal(), T[5], rot=rot, seg=64, minor=10)
    torus(.40, .01, hc, m.glow(3.0), T[5], rot=rot, seg=64, minor=8)
    torus(R * .85, .005, (0, 0, mid + .06), m.glow(1.6), T[5], rot=(-.25, .15, 0), seg=64, minor=8)
    for i in range(3):
        a = ph + PI / 3 + i * 2 * PI / 3
        gem_mesh(.055, (R * 1.0 * math.cos(a), R * 1.0 * math.sin(a), mid + .22 + .08 * (i % 2)), m.gem(3.0), T[5], stretch=1.8)
    gem_mesh(.05, (h.x, h.y, zc + .26), m.gem(3.5), T[5], stretch=2.0)

def collar(c, T, A):
    if not A.get("neck"): return
    p, r = A["neck"]
    # collar already added in sub-types where wanted; add a gold neck band + pendant for all with a neck
    torus(r * .8, .016, tuple(p), c.m.metal(), T[2], rot=(.2, 0, 0), seg=24, minor=8)

def build(c):
    idx = (c.seed * 5 + looks.hash_str(c.family)) % len(NOUNS)
    kind = NOUNS[idx].lower()
    YAWV[0] = YAWS.get(kind, YAW)
    c.root("creature").rotation_euler = (0, 0, YAWV[0])
    T = [None] + [c.tier(i) for i in range(1, 6)]
    mt = c.pal["metal"]; p = c.pal
    c.m.metal = lambda: c.m.custom("Gold", mt, 0.55, 0.32, emit=mt, strength=0.4)
    bc = tuple(0.62 * a + 0.38 * b for a, b in zip(p["stone2"], p["primary"]))
    bc = tuple(min(1.0, v * 1.45) for v in bc)
    c.m.stone2 = lambda: c.m.custom("Body", bc, 0.0, 0.8)
    verts, ru = plinth(c, T, c.uni(.5, .56))
    A = {"eyes": []}
    BUILD[kind](c, T, A)
    ornaments(c, T, A, ru, verts)
    bpy.context.view_layer.update()
    lo, hi = looks._bounds(bpy.data.objects)
    hgt = hi.z
    if hgt > 1.5:
        s = 1.5 / hgt; c._root.scale = (s, s, s)

looks.run("creatures", "world", build, NOUNS, default_seeds=range(0, 30), tags=("creature", "statue"))
