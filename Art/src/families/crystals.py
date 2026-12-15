"""Family: crystals - magical crystals and water features. 10 structural sub-types selected by seed % 10:
0 cluster, 1 split geode, 2 floating orb in cradle, 3 tiered fountain, 4 stone well, 5 hanging lantern,
6 snow globe, 7 prism on stand, 8 flame brazier, 9 spring with lily pads.
tier1 = complete small piece; tier2..5 add orbiting shards, runes + platform, beam + mist + rings, crown + halos."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from looks import *
import looks
from mathutils import Vector, Matrix

NOUNS = ["Geode", "Orb", "Fountain", "Well", "Cluster", "Lantern", "Prism", "Spring"]
SUB = ["cluster", "geode", "orb", "fountain", "well", "lantern", "globe", "prism", "brazier", "spring"]


# ---------------- helpers ----------------
def mesh_obj(name, verts, faces, mat, parent, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if mat: me.materials.append(mat)
    if parent: o.parent = parent
    return o

def crystal(loc, direction, h, r, mat, parent, sides=6, yaw=0.0, tip=0.72):
    """Faceted prism with a pointed top, base at loc, pointing along direction."""
    vs = []
    for k in range(sides):
        a = yaw + 2 * math.pi * k / sides
        vs.append((r * math.cos(a), r * math.sin(a), 0))
    for k in range(sides):
        a = yaw + 2 * math.pi * k / sides
        vs.append((r * math.cos(a) * 0.92, r * math.sin(a) * 0.92, h * tip))
    vs.append((0, 0, h))
    fs = [list(range(sides - 1, -1, -1))]
    for k in range(sides):
        n = (k + 1) % sides
        fs.append([k, n, sides + n, sides + k])
        fs.append([sides + k, sides + n, 2 * sides])
    o = mesh_obj("crystal", vs, fs, mat, parent, loc)
    d = Vector(direction).normalized()
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return o

def lean_dir(a, lean):
    return (math.cos(a) * math.sin(lean), math.sin(a) * math.sin(lean), math.cos(lean))

def rod(p0, p1, r, mat, parent, verts=8):
    p0 = Vector(p0); p1 = Vector(p1); d = p1 - p0
    e = d.normalized().to_track_quat('Z', 'Y').to_euler()
    return cyl(r, d.length, tuple((p0 + p1) / 2), mat, parent, verts=verts, bevel=0, rot=tuple(e))

def dome(name, r, scale, mat, parent, loc, rings=12):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=rings, radius=r)
    for v in bm.verts: v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_outer=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.parent = parent
    if mat: me.materials.append(mat)
    return o

def rock(loc, size, mat, parent, c, squash=0.7):
    o = sphere(size, loc, mat, parent, scale=(c.uni(0.9, 1.3), c.uni(0.9, 1.3), squash), seg=8)
    o.rotation_euler = (0, 0, c.uni(0, 6.28))
    for p in o.data.polygons: p.use_smooth = False
    return o

def ring_pts(n, R, off=0.0):
    return [(math.cos(off + 2 * math.pi * i / n) * R, math.sin(off + 2 * math.pi * i / n) * R) for i in range(n)]


# ---------------- sub-types: each returns (R, H, cz) ----------------
def b_cluster(c, t1, t2):
    sides = c.pick([5, 6, 6, 7, 8])
    cyl(0.4, 0.12, (0, 0, 0.06), c.m.stone(), t1, verts=c.pick([7, 8, 9]), bevel=0)
    for i in range(4): rock((math.cos(i * 1.7 + 0.3) * 0.3, math.sin(i * 1.7 + 0.3) * 0.3, 0.1), c.uni(0.07, 0.12), c.m.stone2(), t1, c)
    crystal((0, 0, 0.1), (c.uni(-.1, .1), c.uni(-.1, .1), 1), c.uni(0.65, 0.8), 0.1 * c.uni(1.0, 1.4), c.m.gem(1.3), t1, sides)
    n = c.rng.randint(5, 8)
    for i in range(n):
        a = 2 * math.pi * i / n + c.uni(-0.2, 0.2); d = c.uni(0.1, 0.25)
        crystal((math.cos(a) * d, math.sin(a) * d, 0.1), lean_dir(a, c.uni(0.25, 0.6)), c.uni(0.3, 0.55), c.uni(0.045, 0.075),
                c.pick([c.m.gem(1.0), c.m.glass(0.75), c.m.gem(1.6)]), t1, sides, c.uni(0, 1))
    for i in range(c.rng.randint(6, 9)):
        a = c.uni(0, 6.28); d = c.uni(0.3, 0.4)
        crystal((math.cos(a) * d, math.sin(a) * d, 0.1), lean_dir(a, c.uni(0.7, 1.1)), c.uni(0.2, 0.35), c.uni(0.04, 0.06), c.m.gem(1.2), t2, sides)
    return 0.42, 0.8, 0.45

def b_geode(c, t1, t2):
    yaw = math.radians(35)
    g1 = group("geode1", t1); g1.rotation_euler = (0, 0, yaw)
    g2 = group("geode2", t2); g2.rotation_euler = (0, 0, yaw)
    sc = (c.uni(0.75, 0.95), 1.0, c.uni(1.05, 1.25)); zc = 0.5
    cyl(0.34, 0.1, (0, 0, 0.05), c.m.stone2(), t1, verts=10, bevel=0)
    dome("shell", 0.42, sc, c.m.stone(), g1, (0, 0, zc))
    dome("inner", 0.34, sc, c.m.primary(), g1, (0.001, 0, zc))
    for i in range(c.rng.randint(14, 20)):
        th = c.uni(0, 6.28); rr = math.sqrt(c.uni(0.0, 0.85)) * 0.8
        y = math.cos(th) * rr * 0.34 * sc[1]; z = math.sin(th) * rr * 0.34 * sc[2]
        x = -math.sqrt(max(0.02, 1 - (y / (0.34 * sc[1])) ** 2 - (z / (0.34 * sc[2])) ** 2)) * 0.34 * sc[0]
        nrm = Vector((x / (0.34 * sc[0]) ** 2, y / (0.34 * sc[1]) ** 2, z / (0.34 * sc[2]) ** 2))
        d = -nrm.normalized() + Vector((c.uni(-.2, .2), c.uni(-.2, .2), c.uni(-.2, .2)))
        crystal((x, y, zc + z), d, c.uni(0.1, 0.26), c.uni(0.03, 0.055), c.pick([c.m.gem(1.2), c.m.glass(0.8)]), g1, c.pick([5, 6]), c.uni(0, 1))
    torus(0.0 + 0.01, 0.01, (0, 0, zc), None, None) if False else None
    for i in range(7):
        a = i * 0.9 + 0.3; rr = c.uni(0.1, 0.16)
        crystal((0.1 + math.cos(a) * 0.12, math.sin(a) * 0.12, zc + math.sin(a * 1.3) * 0.1), (1, c.uni(-.3, .3), c.uni(-.3, .3)),
                c.uni(0.16, 0.3), c.uni(0.04, 0.06), c.m.gem(1.5), g2, 6)
    for i in range(5):
        a = c.uni(0, 6.28)
        crystal((math.cos(a) * 0.3, math.sin(a) * 0.3, 0.1), lean_dir(a, 0.6), c.uni(0.2, 0.32), 0.05, c.m.gem(1.1), t2, 6)
    return 0.45, 0.95, 0.5

def b_orb(c, t1, t2):
    cyl(0.32, 0.1, (0, 0, 0.05), c.m.stone(), t1, verts=c.pick([6, 8, 10]), bevel=0)
    torus(0.27, 0.02, (0, 0, 0.11), c.m.metal(), t1)
    zc = 0.62; ro = c.uni(0.2, 0.26); n = c.pick([3, 4, 4, 5]); off = c.uni(0, 1)
    for x, y in ring_pts(n, 0.24, off):
        a = math.atan2(y, x)
        rod((x, y, 0.1), (math.cos(a) * ro * 0.95, math.sin(a) * ro * 0.95, zc - 0.05), 0.022, c.m.metal(), t1)
        gem_mesh(0.03, (math.cos(a) * ro * 1.0, math.sin(a) * ro * 1.0, zc - 0.03), c.m.gem(), t1)
    sphere(ro, (0, 0, zc), c.m.glass(0.42), t1)
    gem_mesh(ro * 0.5, (0, 0, zc), c.m.gem(2.0), t1, stretch=c.uni(1.4, 1.9))
    torus(ro * 1.25, 0.012, (0, 0, zc), c.m.metal(), t2, rot=(c.uni(0.5, 1.0), c.uni(0, 0.5), 0))
    for i in range(5):
        a = i * 1.26; crystal((math.cos(a) * 0.36, math.sin(a) * 0.36, 0.08), lean_dir(a, 0.5), c.uni(0.18, 0.3), 0.045, c.m.gem(1.2), t2)
    return 0.4, zc + ro + 0.05, zc

def b_fountain(c, t1, t2):
    cyl(0.5, 0.16, (0, 0, 0.08), c.m.stone(), t1, verts=c.pick([8, 10, 12]), r2=0.44, bevel=0)
    cyl(0.44, 0.02, (0, 0, 0.165), c.m.glass(0.6), t1, verts=20, bevel=0)
    torus(0.46, 0.03, (0, 0, 0.16), c.m.stone2(), t1, seg=24)
    cyl(0.07, 0.34, (0, 0, 0.33), c.m.stone2(), t1, verts=8, bevel=0)
    cyl(0.3, 0.1, (0, 0, 0.5), c.m.stone(), t1, verts=c.pick([8, 10]), r2=0.2, bevel=0)
    cyl(0.26, 0.015, (0, 0, 0.555), c.m.glass(0.6), t1, verts=16, bevel=0)
    cyl(0.05, 0.2, (0, 0, 0.62), c.m.metal(), t1, verts=8, bevel=0)
    crystal((0, 0, 0.7), (0, 0, 1), c.uni(0.22, 0.3), 0.06, c.m.gem(1.6), t1, 6)
    for i in range(6):
        a = i * 1.047
        for k in range(4):
            tt = k / 3.0; rr = 0.04 + 0.22 * tt
            sphere(0.018, (math.cos(a) * rr, math.sin(a) * rr, 0.75 - 0.2 * tt * tt - 0.05 + 0.1 * math.sin(tt * 3.14)), c.m.glass(0.7), t1, seg=6)
    # t2: crystals ringing the lower basin
    n = c.rng.randint(8, 11)
    for i in range(n):
        a = 2 * math.pi * i / n
        crystal((math.cos(a) * 0.46, math.sin(a) * 0.46, 0.14), lean_dir(a, c.uni(0.2, 0.5)), c.uni(0.14, 0.26), 0.035, c.m.gem(1.2), t2, 6)
    return 0.5, 0.95, 0.6

def b_well(c, t1, t2):
    cyl(0.42, 0.45, (0, 0, 0.225), c.m.stone(), t1, verts=c.pick([8, 10, 12]), bevel=0)
    cyl(0.33, 0.01, (0, 0, 0.455), c.m.glow(1.6), t1, verts=20, bevel=0)
    torus(0.38, 0.06, (0, 0, 0.45), c.m.stone2(), t1, seg=24)
    for s in (-1, 1):
        box((0.05, 0.05, 0.55), (0, s * 0.4, 0.72), c.m.metal(), t1, bevel=0)
    box((0.06, 0.9, 0.05), (0, 0, 1.0), c.m.metal(), t1, bevel=0)
    cyl(0.5, 0.2, (0, 0, 1.12), c.m.secondary(), t1, verts=4, r2=0.0, rot=(0, 0, math.pi / 4), bevel=0)
    rod((0, 0.0, 0.98), (0, 0, 0.62), 0.008, c.m.metal(), t1, 4)
    cyl(0.07, 0.1, (0, 0, 0.58), c.m.stone2(), t1, verts=8, r2=0.05, bevel=0)
    for s in (-1, 1): gem_mesh(0.045, (0, s * 0.4, 0.97), c.m.gem(1.5), t2)
    n = c.rng.randint(4, 6)
    for i in range(n):
        a = 2 * math.pi * i / n + 0.4
        crystal((math.cos(a) * 0.46, math.sin(a) * 0.46, 0.04), lean_dir(a, 0.4), c.uni(0.2, 0.38), 0.05, c.m.gem(1.2), t2, 6)
    return 0.5, 1.2, 0.6

def b_lantern(c, t1, t2):
    a0 = c.uni(-0.3, 0.3) + math.radians(30)
    cyl(0.26, 0.07, (0, 0, 0.035), c.m.stone(), t1, verts=8, bevel=0)
    cyl(0.04, 0.9, (0, 0, 0.5), c.m.metal(), t1, verts=8, bevel=0)
    arm = 0.3
    tx, ty = math.cos(a0) * arm, math.sin(a0) * arm
    rod((0, 0, 0.92), (tx, ty, 0.95), 0.025, c.m.metal(), t1)
    torus(0.05, 0.012, (0, 0, 0.8), c.m.metal(), t1)
    def lantern(parent, x, y, zt):
        rod((x, y, zt), (x, y, zt - 0.1), 0.008, c.m.metal(), parent, 4)
        zb = zt - 0.1 - 0.13
        cone(0.14, 0.1, (x, y, zt - 0.1 - 0.0), c.m.metal(), parent, verts=6, r2=0.0)
        cyl(0.11, 0.26, (x, y, zb - 0.04 + 0.0), c.m.glass(0.5), parent, verts=6, bevel=0)
        gem_mesh(0.07, (x, y, zb - 0.04), c.m.gem(2.0), parent, stretch=1.4)
        cyl(0.115, 0.03, (x, y, zb - 0.19), c.m.metal(), parent, verts=6, bevel=0)
        for k in range(6):
            a = k * math.pi / 3
            rod((x + math.cos(a) * 0.11, y + math.sin(a) * 0.11, zb - 0.17), (x + math.cos(a) * 0.11, y + math.sin(a) * 0.11, zb + 0.09), 0.008, c.m.metal(), parent, 4)
    lantern(t1, tx, ty, 0.95)
    # t2: second arm with lantern + crystals at foot
    rod((0, 0, 0.8), (-tx * 0.9, -ty * 0.9, 0.82), 0.02, c.m.metal(), t2)
    lantern(t2, -tx * 0.9, -ty * 0.9, 0.82)
    for i in range(4):
        a = i * 1.57 + 0.5
        crystal((math.cos(a) * 0.2, math.sin(a) * 0.2, 0.06), lean_dir(a, 0.4), c.uni(0.14, 0.26), 0.04, c.m.gem(1.2), t2, 6)
    return 0.35, 1.0, 0.7

def b_globe(c, t1, t2):
    cyl(0.32, 0.14, (0, 0, 0.07), c.m.stone2(), t1, verts=c.pick([8, 12]), r2=0.28, bevel=0)
    torus(0.29, 0.025, (0, 0, 0.15), c.m.metal(), t1, seg=24)
    zc = 0.15 + 0.32; R = 0.34
    sphere(R, (0, 0, zc), c.m.glass(0.28), t1)
    sphere(0.26, (0, 0, 0.17), c.m.custom("Snow", (0.9, 0.93, 1.0), 0, 0.9, emit=(0.8, 0.85, 1.0), strength=0.25), t1, scale=(1, 1, 0.3))
    crystal((0, 0, 0.2), (0, 0, 1), c.uni(0.28, 0.38), 0.07, c.m.gem(1.6), t1, 6)
    for i in range(c.rng.randint(3, 5)):
        a = c.uni(0, 6.28); d = c.uni(0.1, 0.2)
        cone(0.05, c.uni(0.14, 0.24), (math.cos(a) * d, math.sin(a) * d, 0.3), c.m.secondary(), t1, verts=6)
    for i in range(14):
        sphere(0.012, (c.uni(-.22, .22), c.uni(-.22, .22), c.uni(0.25, 0.72)), c.m.glow(1.8), t1, seg=6)
    torus(R * 1.1, 0.012, (0, 0, zc), c.m.metal(), t2, rot=(0.9, 0.3, 0))
    for i in range(5):
        a = i * 1.26; crystal((math.cos(a) * 0.4, math.sin(a) * 0.4, 0.06), lean_dir(a, 0.5), c.uni(0.14, 0.24), 0.04, c.m.gem(1.2), t2, 6)
    return 0.42, 0.85, 0.5

def b_prism(c, t1, t2):
    cyl(0.34, 0.1, (0, 0, 0.05), c.m.stone(), t1, verts=c.pick([3, 6, 8]), bevel=0)
    cyl(0.2, 0.18, (0, 0, 0.19), c.m.stone2(), t1, verts=c.pick([6, 8]), r2=0.14, bevel=0)
    zc = 0.58; yaw = c.uni(0, 3)
    cyl(0.17, 0.5, (0, 0, zc), c.m.glass(0.5), t1, verts=3, bevel=0, rot=(0, 0, yaw))
    cyl(0.07, 0.52, (0, 0, zc), c.m.gem(1.6), t1, verts=3, bevel=0, rot=(0, 0, yaw))
    for z in (zc - 0.27, zc + 0.27): cyl(0.19, 0.04, (0, 0, z), c.m.metal(), t1, verts=3, bevel=0, rot=(0, 0, yaw))
    cols = [c.m.glow(1.6), c.m.custom("BeamA", c.pal["cloth"], 0, 0.5, emit=c.pal["cloth"], strength=1.6),
            c.m.custom("BeamB", c.pal["secondary"], 0, 0.5, emit=c.pal["primary"], strength=1.6), c.m.custom("BeamC", c.pal["metal"], 0, 0.5, emit=c.pal["metal"], strength=1.4)]
    base_a = math.radians(35 + 90)
    for i, m in enumerate(cols):
        a = base_a - 0.4 + i * 0.27
        L = 0.5
        box((L, 0.022, 0.022), (math.cos(a) * (0.12 + L / 2), math.sin(a) * (0.12 + L / 2), zc - 0.06 - i * 0.035), m, t1, bevel=0, rot=(0, 0, a))
    # incoming white beam
    box((0.4, 0.02, 0.02), (-math.cos(base_a + 0.5) * 0.32, -math.sin(base_a + 0.5) * 0.32, zc - 0.06), c.m.custom("White", (1, 1, 1), 0, 0.5, emit=(1, 1, 1), strength=2.0), t1, bevel=0, rot=(0, 0, base_a + 0.5))
    for i in range(3):
        a = i * 2.09 + 0.3
        cyl(0.2, 0.04, (0, 0, 0.0), None, None) if False else None
    for i in range(4):
        a = i * 1.57 + 0.7
        gem_mesh(0.07, (math.cos(a) * 0.3, math.sin(a) * 0.3, 0.17), c.m.gem(1.3), t2, stretch=1.8)
    return 0.4, 0.9, 0.58

def b_brazier(c, t1, t2):
    n = c.pick([3, 3, 4])
    for x, y in ring_pts(n, 0.3, c.uni(0, 1)):
        a = math.atan2(y, x)
        rod((x, y, 0.0), (math.cos(a) * 0.15, math.sin(a) * 0.15, 0.48), 0.03, c.m.metal(), t1)
        sphere(0.04, (x, y, 0.02), c.m.metal(), t1, seg=8)
    torus(0.22, 0.02, (0, 0, 0.22), c.m.metal(), t1, seg=24)
    cyl(0.17, 0.2, (0, 0, 0.55), c.m.metal(), t1, verts=c.pick([8, 12]), r2=0.3, bevel=0)
    cyl(0.28, 0.01, (0, 0, 0.64), c.m.stone(), t1, verts=16, bevel=0)
    torus(0.3, 0.025, (0, 0, 0.65), c.m.metal(), t1, seg=24)
    cone(0.17, c.uni(0.4, 0.5), (0, 0, 0.88), c.m.glow(2.0), t1, verts=8)
    for i in range(4):
        a = i * 1.57 + 0.3
        cone(0.08, c.uni(0.22, 0.32), (math.cos(a) * 0.13, math.sin(a) * 0.13, 0.78), c.m.glow(1.6), t1, verts=6)
    gem_mesh(0.08, (0, 0, 0.78), c.m.gem(2.4), t1, stretch=1.6)
    for i in range(8):
        a = i * 0.8; gem_mesh(0.035, (math.cos(a) * 0.2, math.sin(a) * 0.2, 0.68), c.m.gem(1.5), t1)
    for i in range(6):
        a = i * 1.05 + 0.2
        cone(0.05, c.uni(0.25, 0.4), (math.cos(a) * 0.2, math.sin(a) * 0.2, 1.0), c.m.glow(1.5), t2, verts=6)
    for i in range(5):
        a = i * 1.26
        crystal((math.cos(a) * 0.4, math.sin(a) * 0.4, 0.04), lean_dir(a, 0.5), c.uni(0.14, 0.26), 0.04, c.m.gem(1.2), t2, 6)
    return 0.42, 1.2, 0.8

def b_spring(c, t1, t2):
    cyl(0.52, 0.06, (0, 0, 0.03), c.m.stone2(), t1, verts=16, bevel=0)
    cyl(0.42, 0.04, (0, 0, 0.07), c.m.glass(0.65), t1, verts=20, bevel=0)
    n = 9
    for i in range(n):
        a = 2 * math.pi * i / n + c.uni(-0.1, 0.1)
        rock((math.cos(a) * 0.46, math.sin(a) * 0.46, 0.1), c.uni(0.07, 0.11), c.pick([c.m.stone(), c.m.stone2()]), t1, c)
    ang = math.radians(35 + 180)
    bx, by = math.cos(ang) * 0.28, math.sin(ang) * 0.28
    rock((bx, by, 0.2), 0.2, c.m.stone(), t1, c, 1.2)
    rock((bx * 0.8 + 0.06, by * 0.8, 0.45), 0.13, c.m.stone2(), t1, c, 1.2)
    crystal((bx, by, 0.5), (0, 0, 1), c.uni(0.3, 0.4), 0.07, c.m.gem(1.6), t1, 6)
    crystal((bx + 0.07, by + 0.02, 0.5), lean_dir(0.5, 0.4), 0.22, 0.045, c.m.gem(1.2), t1, 6)
    green = c.m.custom("Pad", (0.2, 0.5, 0.25), 0, 0.7)
    for i in range(5):
        a = c.uni(0, 6.28) ; d = c.uni(0.1, 0.34)
        cyl(c.uni(0.06, 0.1), 0.015, (math.cos(a) * d + 0.1, math.sin(a) * d, 0.1), green, t1, verts=10, bevel=0)
    gem_mesh(0.05, (0.12, -0.1, 0.14), c.m.gem(1.6), t1, stretch=1.3)
    for i in range(5):
        a = c.uni(0, 6.28); d = c.uni(0.15, 0.36)
        cyl(c.uni(0.06, 0.09), 0.015, (math.cos(a) * d + 0.1, math.sin(a) * d, 0.1), green, t2, verts=10, bevel=0)
        gem_mesh(0.04, (math.cos(a) * d + 0.1, math.sin(a) * d, 0.14), c.m.gem(1.5), t2, stretch=1.3)
    for i in range(5):
        a = c.uni(0, 6.28)
        crystal((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.06), lean_dir(a, 0.5), c.uni(0.14, 0.26), 0.04, c.m.gem(1.1), t2, 6)
    return 0.55, 0.85, 0.45


BUILDERS = [b_cluster, b_geode, b_orb, b_fountain, b_well, b_lantern, b_globe, b_prism, b_brazier, b_spring]


# ---------------- shared grandeur for tiers 2-5 ----------------
def grandeur(c, t2, t3, t4, t5, R, H, cz):
    # t2: orbiting shards
    n = c.rng.randint(6, 8)
    for i in range(n):
        a = 2 * math.pi * i / n
        gem_mesh(c.uni(0.04, 0.06), (math.cos(a) * R * 1.25, math.sin(a) * R * 1.25, cz + 0.15 * math.sin(a * 2.0)), c.m.gem(1.4), t2, stretch=1.8,
                 rot=(c.uni(0, 3), c.uni(0, 3), 0))
    # t3: platform, rune ring
    cyl(R * 1.5, 0.035, (0, 0, 0.0), c.m.stone2(), t3, verts=c.pick([12, 16]), r2=R * 1.4, bevel=0)
    torus(R * 1.45, 0.012, (0, 0, 0.04), c.m.metal(), t3, seg=40)
    rune_ring(R * 1.3, c.pick([8, 10, 12]), 0.05, 0.1, c.m.glow(1.8), t3)
    for i in range(4):
        a = i * 1.57 + 0.78
        crystal((math.cos(a) * R * 1.5, math.sin(a) * R * 1.5, 0.02), lean_dir(a, 0.3), c.uni(0.18, 0.26), 0.04, c.m.gem(1.5), t3, 6)
    # t4: beam, mist of gems, tilted halo ring
    bh = 0.5
    cyl(0.1, bh, (0, 0, H + bh / 2), c.m.glass(0.22), t4, verts=12, r2=0.02, bevel=0)
    for i in range(10):
        a = c.uni(0, 6.28); d = c.uni(0.1, R * 1.3)
        gem_mesh(c.uni(0.012, 0.025), (math.cos(a) * d, math.sin(a) * d, c.uni(0.1, H + 0.35)), c.m.gem(2.0), t4)
    torus(R * 1.1, 0.015, (0, 0, cz), c.m.metal(), t4, rot=(0.6, -0.4, 0))
    for i in range(4):
        a = i * 1.57 + 0.4
        gem_mesh(0.045, (math.cos(a) * R * 1.1 * 0.9, math.sin(a) * R * 1.1 * 0.4, cz + 0.2 * math.sin(a)), c.m.glow(2.0), t4)
    # t5: crown + big halo + rising star
    zc = H + 0.1
    torus(0.17, 0.02, (0, 0, zc), c.m.metal(), t5, seg=24)
    k = c.pick([6, 7, 8])
    for i in range(k):
        a = 2 * math.pi * i / k
        crystal((math.cos(a) * 0.17, math.sin(a) * 0.17, zc), lean_dir(a, 0.25), c.uni(0.2, 0.3), 0.025, c.m.gem(2.0), t5, 4)
    gem_mesh(0.1, (0, 0, zc + 0.22), c.m.gem(3.0), t5, stretch=1.8)
    torus(R * 1.5, 0.01, (0, 0, cz), c.m.glow(2.2), t5, rot=(0.3, 0.5, 0), seg=64)
    torus(R * 1.45, 0.01, (0, 0, cz + 0.1), c.m.metal(), t5, rot=(-0.8, 0.2, 0), seg=64)
    m = c.rng.randint(8, 10)
    for i in range(m):
        a = 2 * math.pi * i / m
        gem_mesh(c.uni(0.03, 0.05), (math.cos(a) * R * 1.5, math.sin(a) * R * 1.5 * 0.8, cz + 0.2 * math.sin(a * 3)), c.m.gem(2.2), t5, stretch=1.7)


def build(c):
    r = c.root("crystals")
    t = [None] + [c.tier(i) for i in range(1, 6)]
    sub = c.seed % 10
    R, H, cz = BUILDERS[sub](c, t[1], t[2])
    grandeur(c, t[2], t[3], t[4], t[5], R, H, cz)


looks.run("crystals", "world", build, NOUNS, default_seeds=range(0, 30), tags=("crystal", "magic"))
