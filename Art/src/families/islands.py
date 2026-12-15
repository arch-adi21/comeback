"""Family: islands. 10 landform sub-types (seed % 10), each with 5 stages. Original, procedural, CC0."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from looks import *
import looks

NOUNS = ["Isle", "Mesa", "Crag", "Volcano", "Atoll", "Reef", "Peak", "Cascade"]
PI = math.pi
CAM_AZ = math.radians(35)

# ---------------------------------------------------------------- geometry helpers
def chunk(c, prof, h, loc, mat, par, seg=9, jit=0.10, rot=(0, 0, 0), scale=(1, 1, 1), zjit=0.03):
    """Low-poly flat-shaded displaced revolve. prof = [(z_fraction 0..1, radius)], loc = bottom centre."""
    bm = bmesh.new(); rings = []
    tw = c.rng.uniform(0, 6.283)
    for (zf, r) in prof:
        ring = []
        for j in range(seg):
            a = tw + 2 * PI * j / seg
            rr = r * (1 + c.uni(-jit, jit))
            z = zf * h + (c.uni(-zjit, zjit) * h if 0 < zf < 1 else 0)
            ring.append(bm.verts.new((math.cos(a) * rr * scale[0], math.sin(a) * rr * scale[1], z * scale[2])))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for j in range(seg):
            k = (j + 1) % seg
            bm.faces.new((rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("chunk"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("chunk", me); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.parent = par
    me.materials.append(mat)
    return o

def blob(c, r, loc, mat, par, sy=0.7, seg=8, jit=0.14, scale=(1, 1, 1)):
    prof = [(0, 0.35 * r), (0.25, 0.85 * r), (0.55, r), (0.85, 0.7 * r), (1, 0.28 * r)]
    return chunk(c, prof, 2 * r * sy, (loc[0], loc[1], loc[2] - r * sy * 0.5), mat, par, seg=seg, jit=jit, scale=scale)

def under(c, R, depth, loc, mat, par, seg=9):
    """Hanging underside of a floating land (top radius R at loc z, tapering down)."""
    prof = [(0, 0.06), (0.2, 0.28), (0.5, 0.58), (0.8, 0.88), (1, 1.0)]
    return chunk(c, [(z, r * R) for z, r in prof], depth, (loc[0], loc[1], loc[2] - depth), mat, par, seg=seg, jit=0.12)

def cap(c, R, loc, mat, par, h=0.08, seg=9):
    return chunk(c, [(0, R), (0.5, R * 1.02), (1, R * 0.9)], h, loc, mat, par, seg=seg, jit=0.06, zjit=0.0)

def plank(p0, p1, par, mat, w=0.045, t=0.012):
    d = Vector(p1) - Vector(p0); L = d.length
    yaw = math.atan2(d.y, d.x); pitch = math.atan2(d.z, math.hypot(d.x, d.y))
    mid = (Vector(p0) + Vector(p1)) / 2
    return box((L, w, t), tuple(mid), mat, par, bevel=0, rot=(0, -pitch, yaw))

def bridge(c, p0, p1, par):
    plank(p0, p1, par, c.m.secondary(), 0.04, 0.01)
    d = Vector(p1) - Vector(p0)
    for i in range(5):
        t = i / 4.0; q = Vector(p0) + d * t
        cyl(0.008, 0.06, (q.x, q.y, q.z + 0.04), c.m.stone(), par, verts=5, bevel=0)
    for side in (-0.028, 0.028):
        n = Vector((-d.y, d.x, 0)).normalized() * side
        plank(tuple(Vector(p0) + n + Vector((0, 0, .07))), tuple(Vector(p1) + n + Vector((0, 0, .07))), par, c.m.cloth(), 0.008, 0.008)

def tree(c, kind, p, par, s=1.0):
    x, y, z = p
    if kind == "palm":
        lean = c.uni(-0.25, 0.25); la = c.uni(0, 6.28); H = 0.2 * s
        for i in range(4):
            f = i / 3.0
            cyl(0.013 * s, H / 3.2, (x + math.cos(la) * lean * f * H, y + math.sin(la) * lean * f * H, z + H * f + 0.02), c.m.stone2(), par, verts=5, bevel=0)
        tx, ty, tz = x + math.cos(la) * lean * H, y + math.sin(la) * lean * H, z + H + 0.03
        for i in range(6):
            a = 2 * PI * i / 6 + la
            cone(0.03 * s, 0.15 * s, (tx + math.cos(a) * 0.06 * s, ty + math.sin(a) * 0.06 * s, tz), c.m.cloth(), par, verts=4, rot=(0, PI / 2 + 0.6, a))
    elif kind == "pine":
        cyl(0.012 * s, 0.05 * s, (x, y, z + 0.02 * s), c.m.stone(), par, verts=5, bevel=0)
        for i in range(3):
            cone((0.07 - 0.018 * i) * s, 0.09 * s, (x, y, z + (0.07 + 0.06 * i) * s), c.m.secondary() if i == 0 else c.m.cloth(), par, verts=6)
    else:
        cyl(0.014 * s, 0.07 * s, (x, y, z + 0.03 * s), c.m.stone(), par, verts=5, bevel=0)
        blob(c, 0.065 * s, (x, y, z + 0.1 * s), c.m.cloth(), par, sy=0.85, seg=6, jit=0.12)

def hut(c, p, par, s=1.0):
    x, y, z = p; yaw = c.uni(0, 3.14)
    box((0.085 * s, 0.085 * s, 0.06 * s), (x, y, z + 0.03 * s), c.m.metal(), par, bevel=0, rot=(0, 0, yaw))
    cone(0.075 * s, 0.065 * s, (x, y, z + 0.09 * s), c.m.cloth(), par, verts=4, rot=(0, 0, yaw + PI / 4))
    box((0.02 * s, 0.01, 0.03 * s), (x + math.cos(yaw + PI / 2) * 0.0 + math.cos(yaw - 0.0) * 0.0, y, z + 0.025 * s), c.m.glow(), par, bevel=0, rot=(0, 0, yaw)) if False else None

def tower(c, p, par, s=1.0):
    x, y, z = p
    cyl(0.05 * s, 0.2 * s, (x, y, z + 0.1 * s), c.m.stone2(), par, verts=8, bevel=0, r2=0.04 * s)
    torus(0.047 * s, 0.008 * s, (x, y, z + 0.15 * s), c.m.metal(), par, seg=12, minor=4)
    cone(0.075 * s, 0.11 * s, (x, y, z + 0.255 * s), c.m.cloth(), par, verts=8)
    sphere(0.014 * s, (x, y, z + 0.33 * s), c.m.glow(2.0), par, seg=8)
    box((0.016 * s, 0.01, 0.03 * s), (x + 0.04 * s, y - 0.025 * s, z + 0.15 * s), c.m.glow(), par, bevel=0, rot=(0, 0, -0.6))

def cluster(c, p, n, size, par, mat=None, spread=0.08):
    mat = mat or c.m.gem(1.4)
    for i in range(n):
        a = c.uni(0, 6.28); d = c.uni(0, spread) if i else 0
        s = size * c.uni(0.6, 1.2) * (1.3 if i == 0 else 1)
        gem_mesh(s, (p[0] + math.cos(a) * d, p[1] + math.sin(a) * d, p[2] + s * 1.2), mat, par, stretch=c.uni(2.0, 3.0),
                 rot=(c.uni(-.35, .35), c.uni(-.35, .35), c.uni(0, 3)))

def satellite(c, pos, size, par, anchor, kind, crystals=False):
    x, y, z = pos
    under(c, size, size * 1.1, (x, y, z), c.m.stone2(), par, seg=7)
    cap(c, size, (x, y, z), c.m.primary(), par, h=0.05, seg=7)
    if crystals: cluster(c, (x, y, z + 0.05), 3, size * 0.25, par, spread=size * 0.4)
    elif kind != "none": tree(c, kind, (x, y, z + 0.05), par, 0.8 * size / 0.2 if size < 0.2 else 1.0)
    # little roots
    for i in range(2):
        a = c.uni(0, 6.28)
        cone(0.004, 0.012, (x + math.cos(a) * size * 0.3, y + math.sin(a) * size * 0.3, z - size * 1.1 - 0.05), c.m.stone(), par, verts=4, r2=0.02)
    if anchor:
        d = Vector((x - anchor[0], y - anchor[1], 0)).normalized()
        e = (x - d.x * size * 0.85, y - d.y * size * 0.85, z + 0.05)
        bridge(c, anchor, e, par)

def ring_spots(n, r0, r1, surf, a0=0.0, rng=None):
    out = []
    for i in range(n):
        a = a0 + 2 * PI * i / n; r = r0 + (r1 - r0) * ((i * 37) % 10) / 10.0
        out.append((math.cos(a) * r, math.sin(a) * r, surf(r)))
    return out

# ---------------------------------------------------------------- sub-types: each returns info dict
def sub_floating(c, t1, t2):
    R = c.uni(0.42, 0.55); z0 = c.uni(0.38, 0.46); depth = c.uni(0.5, 0.75)
    under(c, R, depth, (0, 0, z0), c.m.stone2(), t1, seg=c.pick([8, 9, 10]))
    cap(c, R, (0, 0, z0 - 0.02), c.m.primary(), t1, h=0.09, seg=10)
    top = z0 + 0.07
    for i in range(c.rng.randint(6, 9)):
        r = c.uni(0.05, 0.7) * R; a = c.uni(0, 6.28)
        zu = z0 - 0.5 * depth * (1 - r / R) - 0.02
        l = c.uni(0.22, 0.45)
        cone(0.004, l, (math.cos(a) * r, math.sin(a) * r, zu - l / 2 + 0.05), c.m.secondary(), t1, verts=5, r2=0.035)
    for i in range(3):
        a = c.uni(0, 6.28)
        blob(c, 0.05, (math.cos(a) * R * 0.85, math.sin(a) * R * 0.85, top), c.m.stone2(), t1, 0.6, 6)
    spots = ring_spots(9, 0.1, R * 0.72, lambda r: top, c.uni(0, 6))
    kind = c.pick(["round", "pine"])
    tree(c, kind, spots[0], t1, 1.1); tree(c, kind, spots[4], t1, 0.9)
    def x2():
        for i in range(4): cyl(0.006, 0.18 + 0.05 * i, (math.cos(i * 1.7) * R * .6, math.sin(i * 1.7) * R * .6, top - 0.1), c.m.glow(), t2, verts=4, bevel=0) if False else None
        for i in range(5):  # glow veins on the underside
            a = c.uni(0, 6.28)
            sphere(0.02, (math.cos(a) * R * 0.78, math.sin(a) * R * 0.78, z0 - depth * 0.25 - i * 0.05), c.m.glow(1.8), t2, seg=6)
    return dict(spots=spots[1:], tower=spots[6], apex=(0, 0, top), R=R * 0.95, bz=top, tree=kind, extra={2: x2},
                fall=(R * 0.9, top, z0 - depth * 0.8), H=top)

def sub_volcano(c, t1, t2, t4=None):
    cap(c, 0.62, (0, 0, 0), c.m.primary(), t1, h=0.06, seg=12)
    H = c.uni(0.7, 0.9); R0 = c.uni(0.45, 0.55); rt = 0.13
    chunk(c, [(0, R0), (0.35, R0 * 0.72), (0.7, R0 * 0.4), (1, rt)], H, (0, 0, 0.04), c.m.stone(), t1, seg=11, jit=0.05)
    cyl(rt * 0.9, 0.025, (0, 0, H + 0.045), c.m.glow(2.2), t1, verts=11, bevel=0)
    cyl(rt * 1.0, 0.02, (0, 0, H + 0.04), c.m.stone2(), t1, verts=11, bevel=0, r2=rt * 1.1)
    def surf(r): return 0.04 + H * max(0.0, min(1.0, 1 - (r - rt) / (R0 - rt))) if r < R0 else 0.06
    slope = math.atan2(H, R0 - rt)
    def streak(az, lenf=0.9, par=t1):
        L = (R0 - rt) / math.cos(slope) * lenf; rm = (R0 + rt) / 2
        box((L, 0.035, 0.012), (math.cos(az) * rm * 1.02, math.sin(az) * rm * 1.02, surf(rm) + 0.018), c.m.glow(2.0), par, bevel=0, rot=(0, slope, az))
    a0 = c.uni(0.2, 1.0)
    for i in range(3): streak(a0 + i * 2.1 + c.uni(-.2, .2), c.uni(0.6, 0.95))
    for i in range(5):
        a = c.uni(0, 6.28); blob(c, c.uni(0.04, 0.08), (math.cos(a) * 0.58, math.sin(a) * 0.58, 0.07), c.m.stone2(), t1, 0.6, 6)
    spots = ring_spots(8, R0 + 0.05, 0.58, surf, c.uni(0, 6))
    def x2():
        for i in range(4):
            sphere(0.06 + 0.02 * i, (0.03 * i, -0.02 * i, H + 0.13 + 0.1 * i), c.m.stone2(), t2, scale=(1, 1, 0.8), seg=8)
    return dict(spots=spots, tower=(math.cos(CAM_AZ + 0.3) * 0.34, math.sin(CAM_AZ + 0.3) * 0.34, surf(0.34)), apex=(0, 0, H + 0.05),
                R=0.6, bz=0.06, tree="pine", extra={2: x2, 4: lambda: [streak(a0 + 1.05 + i * 2.1, 0.9, t4) for i in range(3)]}, fall=None, H=H + 0.05, nohut=False)

def sub_cliff(c, t1, t2):
    cap(c, 0.65, (0, 0, 0), c.m.primary(), t1, h=0.06, seg=12)
    H = c.uni(0.6, 0.75); R = c.uni(0.36, 0.42)
    chunk(c, [(0, R * 1.15), (0.4, R), (0.8, R * 0.95), (1, R * 0.97)], H, (-0.05, -0.03, 0.05), c.m.stone2(), t1, seg=7, jit=0.09, zjit=0.05)
    top = H + 0.05
    cap(c, R * 0.98, (-0.05, -0.03, top - 0.02), c.m.primary(), t1, h=0.07, seg=7)
    az = c.uni(0.3, 1.0)
    fx, fy = -0.05 + math.cos(az) * R * 1.0, -0.03 + math.sin(az) * R * 1.0
    box((0.035, 0.12, top - 0.04), (fx, fy, (top + 0.04) / 2 - 0.005), c.m.glass(0.65), t1, bevel=0, rot=(0, 0, az))
    cyl(0.17, 0.02, (fx + math.cos(az) * 0.15, fy + math.sin(az) * 0.15, 0.07), c.m.glass(0.7), t1, verts=12, bevel=0)
    spots = [(-0.05 + math.cos(a) * R * 0.6, -0.03 + math.sin(a) * R * 0.6, top + 0.07) for a in [az + 1.6 + i * 1.3 for i in range(4)]]
    spots += ring_spots(4, 0.5, 0.6, lambda r: 0.06, az + 0.7)
    for i in range(3):
        a = az + c.uni(-.6, .6); blob(c, c.uni(0.03, 0.06), (fx + math.cos(a) * 0.3, fy + math.sin(a) * 0.3, 0.07), c.m.stone2(), t1, 0.6, 6)
    def x2():
        for i in range(3): sphere(0.02, (fx + math.cos(az) * 0.12 + c.uni(-.1, .1), fy + math.sin(az) * 0.12 + c.uni(-.1, .1), 0.1 + 0.05 * i), c.m.glow(1.5), t2, seg=6)
    return dict(spots=spots, tower=spots[1], apex=(-0.05, -0.03, top + 0.07), R=R * 1.05, bz=top + 0.05, tree="round", extra={2: x2},
                fall=(R * 1.0, top, 0.08), H=top + 0.07)

def sub_arch(c, t1, t2):
    cap(c, 0.62, (0, 0, 0), c.m.primary(), t1, h=0.05, seg=12)
    chunk(c, [(0, 0.55), (0.5, 0.5), (1, 0.45)], 0.3, (0, 0, 0.04), c.m.stone2(), t1, seg=8, jit=0.1)
    cap(c, 0.45, (0, 0, 0.32), c.m.primary(), t1, h=0.05, seg=8)
    yaw = CAM_AZ + PI / 2 + c.uni(-0.3, 0.3); sp = c.uni(0.22, 0.28); ph = c.uni(0.45, 0.6)
    for sgn in (-1, 1):
        x, y = math.cos(yaw) * sp * sgn, math.sin(yaw) * sp * sgn
        chunk(c, [(0, 0.15), (0.3, 0.12), (0.7, 0.11), (1, 0.13)], ph, (x, y, 0.35), c.m.stone(), t1, seg=7, jit=0.12, rot=(c.uni(-.04, .04), c.uni(-.04, .04), 0))
    top = 0.35 + ph
    chunk(c, [(0, 0.1), (0.5, 0.17), (1, 0.14)], 0.16, (0, 0, top - 0.04), c.m.stone2(), t1, seg=8, jit=0.07, scale=(2.3, 0.9, 1), rot=(0, 0, yaw + PI / 2 + PI / 2))
    cap(c, 0.17, (0, 0, top + 0.1), c.m.primary(), t1, h=0.03, seg=6)
    for i in range(3):
        a = c.uni(0, 6.28); blob(c, c.uni(0.04, 0.08), (math.cos(a) * 0.52, math.sin(a) * 0.52, 0.1), c.m.stone2(), t1, 0.6, 6)
    spots = [(math.cos(a) * r, math.sin(a) * r, 0.37) for a, r in [(yaw + 0.5, 0.38), (yaw + 2.0, 0.34), (yaw + 3.6, 0.38), (yaw + 5.0, 0.3), (yaw + 1.2, 0.18)]]
    def x2():
        gem_mesh(0.07, (0, 0, 0.5), c.m.gem(1.6), t2, stretch=1.8)
        cluster(c, (0, 0, 0.37), 3, 0.03, t2, spread=0.1)
    return dict(spots=spots, tower=spots[3], apex=(0, 0, top + 0.12), R=0.5, bz=0.37, tree="pine", extra={2: x2}, fall=(0.5, 0.35, 0.07), H=top + 0.12)

def sub_ice(c, t1, t2):
    cap(c, 0.62, (0, 0, 0), c.m.glass(0.8), t1, h=0.05, seg=12)
    H = c.uni(0.85, 1.0); R = c.uni(0.33, 0.4)
    def rr(z, R_, H_): return R_ * (1 - z / H_) + 0.02
    chunk(c, [(0, R), (0.5, R * 0.65), (1, 0.03)], H, (0, 0, 0.04), c.m.stone2(), t1, seg=6, jit=0.14, zjit=0.06)
    capb = rr(0.5 * H, R, H) + 0.03
    chunk(c, [(0, capb * 1.0), (0.4, capb * 0.55), (1, 0.01)], H * 0.52, (0, 0, 0.04 + 0.5 * H), c.m.glass(0.9), t1, seg=6, jit=0.05, zjit=0.0)
    for sgn in (-1, 1):
        a = CAM_AZ + sgn * c.uni(1.3, 2.0); h2 = H * c.uni(0.4, 0.55)
        chunk(c, [(0, 0.17), (1, 0.01)], h2, (math.cos(a) * 0.27, math.sin(a) * 0.27, 0.04), c.m.stone2(), t1, seg=5, jit=0.12)
        chunk(c, [(0, 0.1), (1, 0.01)], h2 * 0.5, (math.cos(a) * 0.27, math.sin(a) * 0.27, 0.04 + h2 * 0.5), c.m.glass(0.9), t1, seg=5, jit=0.05)
    for i in range(5):
        a = c.uni(0, 6.28); blob(c, c.uni(0.04, 0.08), (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.07), c.m.glass(0.9), t1, 0.6, 5)
    spots = ring_spots(9, 0.44, 0.58, lambda r: 0.05, c.uni(0, 6))
    def x2():
        for i in range(4):
            a = c.uni(0, 6.28); cluster(c, (math.cos(a) * 0.5, math.sin(a) * 0.5, 0.05), 2, 0.035, t2, c.m.glass(0.9), 0.05)
    return dict(spots=spots, tower=spots[2], apex=(0, 0, H + 0.04), R=0.6, bz=0.05, tree="pine", extra={2: x2}, fall=None, H=H + 0.04)

def sub_dune(c, t1, t2):
    cap(c, 0.68, (0, 0, 0), c.m.primary(), t1, h=0.08, seg=12)
    ba = CAM_AZ + PI + c.uni(-0.6, 0.6)
    for i in range(3):
        a = ba + c.uni(-0.9, 0.9)
        blob(c, c.uni(0.3, 0.42), (math.cos(a) * 0.3, math.sin(a) * 0.3, 0.06), c.m.primary(), t1, sy=c.uni(0.35, 0.5), seg=9, jit=0.09)
    ox, oy = math.cos(CAM_AZ) * 0.2 + c.uni(-.05, .05), math.sin(CAM_AZ) * 0.2 + c.uni(-.05, .05)
    cyl(0.17, 0.02, (ox, oy, 0.085), c.m.glass(0.75), t1, verts=10, bevel=0)
    cyl(0.2, 0.02, (ox, oy, 0.075), c.m.cloth(), t1, verts=10, bevel=0)
    kind = "palm"
    ps = []
    for i in range(4):
        a = i * 1.6 + c.uni(0, 1); p = (ox + math.cos(a) * 0.23, oy + math.sin(a) * 0.23, 0.09); ps.append(p)
    for p in ps[:3]: tree(c, "palm", p, t1, 1.0)
    for i in range(4):
        a = c.uni(0, 6.28); blob(c, 0.03, (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.09), c.m.stone2(), t1, 0.6, 5)
    spots = ps[3:] + [(math.cos(ba + a) * 0.45, math.sin(ba + a) * 0.45, 0.2) for a in (-.5, .4, 1.0)]
    def x2():
        box((0.1, 0.07, 0.02), (ox, oy, 0.1), c.m.cloth(), t2, bevel=0, rot=(0, 0, c.uni(0, 3)))
        cyl(0.02, 0.1, (ox - 0.1, oy + 0.1, 0.14), c.m.metal(), t2, verts=6, bevel=0)
    return dict(spots=spots, tower=spots[1], apex=(spots[1][0], spots[1][1], 0.2), R=0.68, bz=0.08, tree="palm", extra={2: x2}, fall=None, H=0.3)

def sub_atoll(c, t1, t2):
    cyl(0.72, 0.03, (0, 0, 0.015), c.m.glass(0.6), t1, verts=20, bevel=0)
    cyl(0.4, 0.03, (0, 0, 0.04), c.m.glass(0.85), t1, verts=14, bevel=0)
    n = c.rng.randint(7, 9); R = c.uni(0.4, 0.46); spots = []
    for i in range(n):
        a = 2 * PI * i / n + c.uni(-.1, .1)
        r = c.uni(0.1, 0.17) * (1.4 if i % 3 == 0 else 1)
        blob(c, r, (math.cos(a) * R, math.sin(a) * R, 0.05), c.m.primary(), t1, sy=0.4, seg=7, jit=0.12)
        blob(c, r * 0.8, (math.cos(a) * (R + r * 0.3), math.sin(a) * (R + r * 0.3), 0.03), c.m.stone2(), t1, sy=0.35, seg=6)
        spots.append((math.cos(a) * R, math.sin(a) * R, 0.05 + r * 0.4 * 0.5))
    for p in spots[::2][:4]: tree(c, "palm", p, t1, c.uni(0.9, 1.15))
    rest = [p for p in spots if p not in spots[::2][:4]]
    def x2():
        for i in range(3):
            a = c.uni(0, 6.28); r = c.uni(0.55, 0.65)
            box((0.12, 0.05, 0.02), (math.cos(a) * r, math.sin(a) * r, 0.04), c.m.metal(), t2, bevel=0, rot=(0, 0, a))
    return dict(spots=rest, tower=rest[1], apex=(rest[1][0], rest[1][1], 0.1), R=0.55, bz=0.06, tree="palm", extra={2: x2}, fall=None, H=0.3)

def sub_canyon(c, t1, t2):
    cap(c, 0.66, (0, 0, 0), c.m.secondary(), t1, h=0.06, seg=12)
    yaw = CAM_AZ + c.uni(-0.2, 0.2); sp = c.uni(0.24, 0.3); H = c.uni(0.5, 0.65)
    spots = []
    for sgn in (-1, 1):
        x, y = -math.sin(yaw) * sp * sgn, math.cos(yaw) * sp * sgn
        chunk(c, [(0, 0.38), (0.4, 0.34), (0.8, 0.32), (1, 0.26)], H * c.uni(0.9, 1.1), (x, y, 0.04), c.m.stone2(), t1, seg=7, jit=0.12,
              scale=(1.35, 0.55, 1), rot=(0, 0, yaw), zjit=0.06)
        chunk(c, [(0, 0.2), (0.6, 0.15), (1, 0.05)], H * 0.5, (x + math.cos(yaw) * 0.25, y + math.sin(yaw) * 0.25, 0.04 + H * 0.9), c.m.stone(), t1, seg=5, jit=0.15)
        spots.append((x, y, 0.04 + H + 0.03))
    for i in range(4):
        a = c.uni(0, 6.28); cluster(c, (math.cos(yaw) * (i - 1.5) * 0.14 + c.uni(-.04, .04), math.sin(yaw) * (i - 1.5) * 0.14, 0.06), c.rng.randint(2, 3), c.uni(0.03, 0.05), t1, spread=0.05)
    for i in range(5):
        a = c.uni(0, 6.28); blob(c, c.uni(0.03, 0.06), (math.cos(a) * 0.58, math.sin(a) * 0.58, 0.08), c.m.stone2(), t1, 0.6, 6)
    def x2():
        for i in range(3):
            cluster(c, (math.cos(yaw) * (i - 1) * 0.22, math.sin(yaw) * (i - 1) * 0.22, 0.06), 3, 0.05, t2, spread=0.07)
    spots = [(-math.sin(yaw) * sp * s, math.cos(yaw) * sp * s, 0.04 + H + 0.03) for s in (-1, 1)] + \
            [(math.cos(yaw + a) * 0.55, math.sin(yaw + a) * 0.55, 0.06) for a in (1.4, -1.4, 2.0)]
    return dict(spots=spots, tower=spots[0], apex=(spots[1][0], spots[1][1], spots[1][2]), R=0.65, bz=0.06, tree="pine", extra={2: x2},
                fall=None, H=0.04 + H + 0.03)

def sub_terrace(c, t1, t2):
    n = c.rng.randint(5, 7); r0 = c.uni(0.58, 0.66); dz = c.uni(0.09, 0.12)
    zs = []; spots = []
    for i in range(n):
        r = r0 * (1 - i / (n + 0.6)); z = i * dz
        chunk(c, [(0, r * 1.04), (1, r)], dz + 0.01, (0, 0, z), c.m.stone2(), t1, seg=12, jit=0.06, zjit=0.0)
        top_r = r - 0.02
        wet = (i % 2 == 0)
        cyl(top_r, 0.015, (0, 0, z + dz + 0.002), c.m.glass(0.85) if wet and i > 0 else c.m.primary(), t1, verts=12, bevel=0)
        zs.append((r, z + dz + 0.01))
    def surf(rr):
        for r, z in zs:
            if rr <= r: best = z
        return best if zs else 0
    for i in range(1, n - 1):
        r, z = zs[i]
        for k in range(2):
            a = c.uni(0, 6.28); spots.append((math.cos(a) * r * 0.8, math.sin(a) * r * 0.8, z))
    top = zs[-1][1]
    tree(c, "round", spots[1], t1, 0.9)
    hut(c, (0, 0, top), t1, 1.2)
    def x2():
        for i in range(3):
            a = CAM_AZ + (i - 1) * 0.5; z = zs[1][1]
            for j in range(3): cone(0.012, 0.03, (math.cos(a) * (zs[1][0] * 0.8 - j * 0.05), math.sin(a) * (zs[1][0] * 0.8 - j * 0.05), z + 0.02), c.m.cloth(), t2, verts=5)
    return dict(spots=spots[2:], tower=spots[3], apex=(0, 0, top), R=r0, bz=zs[0][1], tree=c.pick(["round", "pine"]), extra={2: x2},
                fall=(zs[1][0], zs[1][1], 0.02), H=top + 0.1)

def sub_cave(c, t1, t2):
    cap(c, 0.66, (0, 0, 0), c.m.primary(), t1, h=0.06, seg=12)
    H = c.uni(0.55, 0.7); R = c.uni(0.5, 0.56)
    chunk(c, [(0, R), (0.3, R * 0.95), (0.6, R * 0.78), (0.9, R * 0.5), (1, R * 0.35)], H, (0, 0, 0.04), c.m.stone2(), t1, seg=10, jit=0.07, zjit=0.04)
    cap(c, R * 0.38, (0, 0, H + 0.02), c.m.primary(), t1, h=0.05, seg=8)
    az = CAM_AZ + c.uni(-0.35, 0.35); rr = R * 0.93
    px, py, pz = math.cos(az) * rr, math.sin(az) * rr, 0.04 + H * 0.25
    cyl(0.14, 0.06, (px - math.cos(az) * 0.01, py - math.sin(az) * 0.01, pz), c.m.glow(2.0), t1, verts=12, bevel=0, rot=(0, PI / 2, az))
    cyl(0.12, 0.07, (px, py, pz), c.m.stone(), t1, verts=12, bevel=0, rot=(0, PI / 2, az), r2=0.1) if False else None
    torus(0.15, 0.028, (px + math.cos(az) * 0.03, py + math.sin(az) * 0.03, pz), c.m.metal(), t1, rot=(PI / 2, 0, az + PI / 2), seg=14, minor=5)
    cyl(0.1, 0.08, (px + math.cos(az) * 0.012, py + math.sin(az) * 0.012, pz), c.m.stone(), t1, verts=10, bevel=0, rot=(0, PI / 2, az))
    for i in range(3):
        a = az + c.uni(-.7, .7); blob(c, c.uni(0.03, 0.06), (math.cos(a) * 0.62, math.sin(a) * 0.62, 0.08), c.m.stone2(), t1, 0.6, 6)
    spots = [(math.cos(a) * R * 0.2, math.sin(a) * R * 0.2, H + 0.07) for a in (0.5, 2.5, 4.5)]
    spots += ring_spots(5, 0.58, 0.62, lambda r: 0.06, az + 1.0)
    tree(c, "pine", spots[0], t1, 1.0)
    def x2():
        for i in range(4):
            a = az + (i - 1.5) * 0.22; sphere(0.02, (math.cos(a) * (rr + 0.17), math.sin(a) * (rr + 0.17), 0.07), c.m.glow(1.8), t2, seg=6)
    return dict(spots=spots[1:], tower=spots[1], apex=(0, 0, H + 0.1), R=0.62, bz=0.06, tree="pine", extra={2: x2},
                fall=None, H=H + 0.1)

SUBS = [sub_floating, sub_volcano, sub_cliff, sub_arch, sub_ice, sub_dune, sub_atoll, sub_canyon, sub_terrace, sub_cave]

# ---------------------------------------------------------------- build
def build(c):
    c.root("island")
    t1, t2, t3, t4, t5 = [c.tier(i) for i in range(1, 6)]
    seed = c.seed
    sub = SUBS[seed % 10]
    info = sub(c, t1, t2, t4) if sub is sub_volcano else sub(c, t1, t2)
    spots = list(info["spots"]); c.rng.shuffle(spots)
    kind = info["tree"]; R = info["R"]; bz = info["bz"]; H = info["H"]
    if "tree_extra" not in info: pass
    # TIER 2: village life
    ex = info["extra"]
    ex[2]()
    for p in spots[:4]: tree(c, kind, p, t2, c.uni(0.85, 1.1))
    hut(c, spots[4 % len(spots)], t2, 1.0)
    if len(spots) > 5: hut(c, spots[5], t2, 0.85)
    # glow lantern ring on main body
    for i in range(3):
        p = spots[(i + 2) % len(spots)]
        cyl(0.006, 0.05, (p[0] * 1.05, p[1] * 1.05, p[2] + 0.03), c.m.stone(), t2, verts=4, bevel=0)
        sphere(0.014, (p[0] * 1.05, p[1] * 1.05, p[2] + 0.07), c.m.glow(2.0), t2, seg=6)
    # TIER 3: floating satellites and bridges
    base_a = CAM_AZ + c.uni(-0.5, 0.5)
    sats = []
    for i in range(2):
        a = base_a + i * c.uni(1.7, 2.6) - 0.6
        d = R + c.uni(0.16, 0.22); sz = c.uni(0.09, 0.12)
        zz = bz + c.uni(0.06, 0.2)
        sats.append((a, d, sz, zz))
        anchor = (math.cos(a) * R * 0.92, math.sin(a) * R * 0.92, bz + 0.03)
        satellite(c, (math.cos(a) * d, math.sin(a) * d, zz), sz, t3, anchor, kind)
    glow_ring_z = max(0.05, bz * 0.5)
    for i in range(6):
        a = 2 * PI * i / 6 + c.uni(0, 1)
        sphere(0.012, (math.cos(a) * (R + 0.04), math.sin(a) * (R + 0.04), bz + 0.02), c.m.glow(1.8), t3, seg=6)
    if len(spots) > 7: hut(c, spots[7], t3, 0.9)
    # TIER 4: tower, waterfall of glow, crystals, third satellite
    tower(c, info["tower"], t4, 1.0)
    az4 = CAM_AZ + c.uni(-0.8, 0.8)
    if info["fall"]:
        fr, ft, fb = info["fall"]
        L = ft - fb
        box((0.03, 0.1, L), (math.cos(az4) * fr, math.sin(az4) * fr, fb + L / 2), c.m.glow(1.6), t4, bevel=0, rot=(0, 0, az4))
        for i in range(4):
            sphere(0.018, (math.cos(az4) * (fr + 0.02), math.sin(az4) * (fr + 0.02) + c.uni(-.03, .03), fb - 0.04 - i * 0.07), c.m.glow(1.6), t4, seg=6)
    else:
        for i in range(3):
            a = az4 + i * 2.1
            cluster(c, (math.cos(a) * (R * 0.8), math.sin(a) * (R * 0.8), bz), 3, 0.05, t4, spread=0.07)
    a3 = base_a + 3.4; d3 = R + 0.22
    satellite(c, (math.cos(a3) * d3, math.sin(a3) * d3, bz + c.uni(0.15, 0.3)), 0.09, t4,
              (math.cos(a3) * R * 0.92, math.sin(a3) * R * 0.92, bz + 0.03), kind, crystals=True)
    if 4 in ex: ex[4]()
    for p in spots[8:11]: cluster(c, p, 2, 0.035, t4, spread=0.04)
    # TIER 5: legendary crown
    ax, ay, az_ = info["apex"]
    top_z = max(az_, H) + 0.26
    gem_mesh(0.09, (ax, ay, top_z), c.m.gem(2.4), t5, stretch=1.9)
    torus(0.14, 0.01, (ax, ay, top_z), c.m.metal(), t5, rot=(0.5, 0.2, 0), seg=40, minor=8)
    torus(0.19, 0.008, (ax, ay, top_z), c.m.metal(), t5, rot=(-0.4, 0.5, 0), seg=40, minor=8)
    for i in range(8):
        a = 2 * PI * i / 8
        gem_mesh(0.022, (ax + math.cos(a) * 0.22, ay + math.sin(a) * 0.22, top_z + math.sin(a * 2) * 0.07), c.m.gem(1.8), t5, stretch=1.7, rot=(0.3, 0, a))
    # beam of light
    cyl(0.012, max(0.1, top_z - az_ - 0.16), (ax, ay, (top_z + az_ + 0.16) / 2 - 0.08), c.m.glow(2.5), t5, verts=6, bevel=0)
    torus(R * 1.05, 0.012, (0, 0, bz + 0.03), c.m.glow(2.0), t5, seg=48, minor=6)
    for i in range(2):
        a = base_a + 4.9 + i * 1.3
        satellite(c, (math.cos(a) * (R + 0.26), math.sin(a) * (R + 0.26), bz + 0.2 + 0.12 * i), 0.08, t5,
                  (math.cos(a) * R * 0.92, math.sin(a) * R * 0.92, bz + 0.03), kind, crystals=True)
    hut(c, spots[-1], t5, 1.1)
    tower(c, spots[-2], t5, 0.8)

looks.run("islands", "world", build, NOUNS, default_seeds=range(0, 30), tags=("island", "landscape"))
