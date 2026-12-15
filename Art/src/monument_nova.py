import sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import bpy, bmesh
import mystic as M
from mathutils import Vector, Euler

NAME = "monument_nova"
M.reset()
PI = math.pi
rnd = random.Random(7)
st, stl, au = M.stone(), M.stone_light(), M.gold()
OG = M.mat("OrangeGlass", (0.85, 0.20, 0.0), 0.0, 0.08, emit=(1.0, 0.22, 0.0), emit_strength=0.6, alpha=0.88)
OGL = M.mat("OrangeGlow", (1.0, 0.28, 0.0), 0.0, 0.5, emit=(1.0, 0.26, 0.0), emit_strength=1.1)
WHITE = M.mat("WhiteLight", (1, 1, 1), 0.0, 0.3, emit=(1, 0.97, 0.9), emit_strength=1.6, alpha=0.8)
CLEAR = M.mat("ClearGlass", (0.8, 0.9, 1.0), 0.0, 0.05, emit=(0.8, 0.9, 1.0), emit_strength=0.25, alpha=0.45)
SPECTRUM = [(1.0, 0.1, 0.1), (1.0, 0.45, 0.0), (1.0, 0.85, 0.1), (0.2, 0.85, 0.25), (0.1, 0.65, 1.0), (0.25, 0.25, 1.0), (0.65, 0.2, 0.95)]
def smat(i, a=0.5, e=0.9): return M.mat("Spec%d_%.2f_%.1f" % (i % 7, a, e), SPECTRUM[i % 7], 0.0, 0.1, emit=SPECTRUM[i % 7], emit_strength=e, alpha=a)

root = M.group(NAME)
t1, t2, t3, t4, t5 = [M.group("tier%d" % i, root) for i in range(1, 6)]
HZ = 0.72   # height of the splitting prism / light axis

def mkobj(me, mat, parent, name):
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    return o

def fan_wedge(a0, a1, L, x0, z0, mat, parent, thick=0.006, name="ray"):
    """Thin wedge in the XZ plane from apex (x0,z0), between angles a0..a1 (rad, up positive), length L."""
    bm = bmesh.new()
    pts = [(0, 0), (L * math.cos(a0), L * math.sin(a0)), (L * math.cos(a1), L * math.sin(a1))]
    for y in (-thick / 2, thick / 2):
        for p in pts: bm.verts.new((x0 + p[0], y, z0 + p[1]))
    bm.verts.ensure_lookup_table(); v = bm.verts
    bm.faces.new((v[0], v[1], v[2])); bm.faces.new((v[5], v[4], v[3]))
    bm.faces.new((v[0], v[3], v[4], v[1])); bm.faces.new((v[1], v[4], v[5], v[2])); bm.faces.new((v[2], v[5], v[3], v[0]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return mkobj(me, mat, parent, name)

def arc_tube(rY, rZ, zc, r, mat, parent, name, a0=0.0, a1=PI, n=36, m=8):
    """Partial elliptical tube in the YZ plane."""
    bm = bmesh.new(); rings = []
    for i in range(n + 1):
        t = a0 + (a1 - a0) * i / n
        c = Vector((0, rY * math.cos(t), zc + rZ * math.sin(t)))
        tan = Vector((0, -rY * math.sin(t), rZ * math.cos(t))).normalized()
        nrm = Vector((0, rY * math.cos(t) / rY * 0 + math.cos(t) * rZ, math.sin(t) * rY)).normalized()
        nrm = Vector((0, rZ * math.cos(t), rY * math.sin(t))).normalized()
        bn = Vector((1, 0, 0))
        ring = []
        for j in range(m):
            q = 2 * PI * j / m
            ring.append(bm.verts.new(c + nrm * math.cos(q) * r + bn * math.sin(q) * r))
        rings.append(ring)
    for i in range(n):
        for j in range(m):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % m], rings[i + 1][(j + 1) % m], rings[i + 1][j]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return mkobj(me, mat, parent, name)

def hexseg(r, h, z, mat, parent, name, r2=None):
    return M.cyl(r=r, h=h, loc=(0, 0, z + h / 2), material=mat, parent=parent, verts=6, bevel=0.004, name=name, r2=r2)

# ======================= TIER 1: plinth + glowing orange prism =======================
M.cyl(r=0.48, h=0.05, loc=(0, 0, 0.025), material=st, parent=t1, verts=48, bevel=0.01, name="plinth_base")
M.cyl(r=0.42, h=0.06, loc=(0, 0, 0.08), material=stl, parent=t1, verts=48, bevel=0.01, name="plinth_mid")
M.torus(R=0.42, r=0.013, loc=(0, 0, 0.112), material=au, parent=t1, name="plinth_trim")
M.cyl(r=0.20, h=0.05, loc=(0, 0, 0.14), material=st, parent=t1, verts=6, bevel=0.01, name="pedestal")
M.cyl(r=0.155, h=0.045, loc=(0, 0, 0.19), material=au, parent=t1, verts=6, bevel=0.008, name="collar_low")
hexseg(0.10, 0.33, 0.21, OG, t1, "prism_main")
M.cyl(r=0.10, h=0.09, loc=(0, 0, 0.585), material=OG, parent=t1, verts=6, bevel=0, r2=0.012, name="prism_tip")
hexseg(0.13, 0.035, 0.30, au, t1, "collar_mid")
hexseg(0.115, 0.025, 0.47, au, t1, "collar_top")
M.gem_mesh(0.035, (0, 0, 0.38), OGL, t1, stretch=1.6, name="core_glow")
for i in range(6):
    a = 2 * PI * i / 6 + PI / 6
    M.rune(i * 5 + 1, 0.04, (math.cos(a) * 0.33, math.sin(a) * 0.33, 0.118), OGL, t1, rot=(0, 0, a + PI / 2), name="base_rune%d" % i)
    M.box((0.045, 0.045, 0.035), (math.cos(a) * 0.215, math.sin(a) * 0.215, 0.13), au, t1, bevel=0.004, rot=(0, 0, a))
for i in range(3):
    a = 2 * PI * i / 3 + PI / 2
    M.gem_mesh(0.035, (math.cos(a) * 0.30, math.sin(a) * 0.30, 0.18), OG, t1, stretch=1.7, name="plinth_crystal%d" % i)
    M.cyl(r=0.03, h=0.03, loc=(math.cos(a) * 0.30, math.sin(a) * 0.30, 0.13), material=au, parent=t1, verts=6, name="crystal_seat%d" % i)

# ======================= TIER 2: the prism splits white light =======================
# big triangular glass prism lying on its side, resting on the spire tip
M.cyl(r=0.05, h=0.03, loc=(0, 0, 0.62), material=au, parent=t2, verts=6, bevel=0.004, name="cradle")
BP = M.cyl(r=0.135, h=0.17, loc=(0, 0, HZ), material=CLEAR, parent=t2, verts=3, bevel=0.004, rot=(PI / 2, 0, 0), name="big_prism")
for s in (-1, 1):
    M.cyl(r=0.145, h=0.012, loc=(0, s * 0.092, HZ), material=au, parent=t2, verts=3, bevel=0.003, rot=(PI / 2, 0, 0), name="prism_frame%d" % s)
# source post and white input beam
M.cyl(r=0.022, h=0.55, loc=(-0.44, 0, 0.115 + 0.275), material=au, parent=t2, verts=12, bevel=0.004, name="source_post")
M.cyl(r=0.05, h=0.04, loc=(-0.44, 0, 0.13), material=au, parent=t2, verts=12, bevel=0.004, name="source_foot")
M.sphere(0.045, (-0.44, 0, HZ), WHITE, t2, name="source_sun")
M.torus(R=0.07, r=0.008, loc=(-0.44, 0, HZ), material=au, parent=t2, rot=(0, PI / 2, 0), name="source_ring")
M.box((0.30, 0.022, 0.022), (-0.27, 0, HZ), WHITE, t2, bevel=0.003, name="input_beam")
# focusing lens on the input beam
M.torus(R=0.085, r=0.009, loc=(-0.30, 0, HZ), material=au, parent=t2, rot=(0, PI / 2, 0), name="input_lens_ring")
M.cyl(r=0.083, h=0.008, loc=(-0.30, 0, HZ), material=CLEAR, parent=t2, verts=32, bevel=0, rot=(0, PI / 2, 0), name="input_lens")
# the spectrum fan: red (top) to violet (bottom), correct order
SPREAD = math.radians(22)
def fan(L, spread, alpha, e, parent, tag, x0=0.13, z0=HZ, tilt=0.0, bands=7, thick=0.006):
    for i in range(bands):
        a_hi = spread - 2 * spread * i / bands + tilt
        a_lo = spread - 2 * spread * (i + 1) / bands + tilt
        fan_wedge(a_lo, a_hi, L, x0, z0, smat(i, alpha, e), parent, thick=thick, name="%s%d" % (tag, i))
fan(0.50, SPREAD, 0.55, 1.0, t2, "ray")
# thin bright core rays inside the fan
for i in range(7):
    a = SPREAD - 2 * SPREAD * (i + 0.5) / 7
    fan_wedge(a - 0.004, a + 0.004, 0.52, 0.13, HZ, smat(i, 0.95, 1.6), t2, thick=0.008, name="core%d" % i)

# ======================= TIER 3: pillars, giant lens, armillary rings, cards =======================
# four gradient glass pillars
for k in range(4):
    a = PI / 4 + k * PI / 2
    px, py = math.cos(a) * 0.35, math.sin(a) * 0.35
    M.cyl(r=0.06, h=0.03, loc=(px, py, 0.135), material=au, parent=t3, verts=6, bevel=0.004, name="pillar_base%d" % k)
    z = 0.15
    for j in range(7):
        M.cyl(r=0.042, h=0.046, loc=(px, py, z + 0.023), material=smat(j, 0.8, 0.7), parent=t3, verts=6, bevel=0.002, name="pillar%d_band%d" % (k, j))
        z += 0.046
    M.cyl(r=0.05, h=0.02, loc=(px, py, z + 0.01), material=au, parent=t3, verts=6, bevel=0.003, name="pillar_cap%d" % k)
    M.cyl(r=0.042, h=0.07, loc=(px, py, z + 0.055), material=OG, parent=t3, verts=6, bevel=0, r2=0.004, name="pillar_tip%d" % k)
# giant lens catching the fan
M.torus(R=0.20, r=0.016, loc=(0.40, 0, HZ), material=au, parent=t3, rot=(0, PI / 2, 0), name="giant_lens_ring")
M.torus(R=0.20, r=0.006, loc=(0.40, 0, HZ), material=OGL, parent=t3, rot=(0, PI / 2, 0), name="giant_lens_inner")
M.cyl(r=0.195, h=0.01, loc=(0.40, 0, HZ), material=smat(2, 0.12, 0.3), parent=t3, verts=48, bevel=0, rot=(0, PI / 2, 0), name="giant_lens_glass")
M.cyl(r=0.016, h=0.52, loc=(0.40, 0, 0.115 + 0.26 - 0.2 + 0.0), material=au, parent=t3, verts=10, bevel=0.003, name="lens_stand") if False else None
M.box((0.05, 0.05, 0.05), (0.40, 0, HZ - 0.2), au, t3, bevel=0.005, name="lens_mount_low")
M.box((0.04, 0.04, 0.50 - 0.2 - 0.04), (0.40, 0, (0.115 + HZ - 0.2) / 2 + 0.0), au, t3, bevel=0.004, name="lens_stand")
# armillary rings around the spire
GC = Vector((0, 0, 0.50))
for nm, eul in (("ringA", Euler((math.radians(25), 0, 0))), ("ringB", Euler((0, math.radians(-30), math.radians(50))))):
    M.torus(R=0.34, r=0.010, loc=tuple(GC), material=au, parent=t3, rot=tuple(eul), name=nm)
    for k in range(5):
        v = Vector((0.34 * math.cos(2 * PI * k / 5), 0.34 * math.sin(2 * PI * k / 5), 0)); v.rotate(eul)
        M.gem_mesh(0.022, tuple(GC + v), OG if k % 2 else smat(k, 0.9, 1.0), t3, stretch=1.5, name=nm + "_gem%d" % k)
M.rune_ring(radius=0.38, count=16, size=0.032, z=0.118, material=OGL, parent=t3)
# floating cards and cubes
for i in range(14):
    a = 2 * PI * i / 14 + rnd.uniform(-0.1, 0.1)
    r = rnd.uniform(0.44, 0.56); z = rnd.uniform(0.25, 0.95)
    rot = (rnd.uniform(0, PI), rnd.uniform(0, PI), a)
    if i % 2 == 0:
        M.box((0.07, 0.004, 0.10), (math.cos(a) * r, math.sin(a) * r, z), smat(i, 0.55, 0.9), t3, bevel=0.0, rot=rot, name="card%d" % i)
    else:
        M.box((0.04, 0.04, 0.04), (math.cos(a) * r, math.sin(a) * r, z), smat(i, 0.8, 1.0), t3, bevel=0.004, rot=rot, name="cube%d" % i)

# ======================= TIER 4: rainbow arc, stacked crown, second fan =======================
for i, (zc) in enumerate(range(7)):
    arc_tube(0.42 + 0.016 * (6 - i), 0.84 + 0.016 * (6 - i), 0.06, 0.008, smat(i, 0.85, 1.1), t4, "rainbow%d" % i)
z = HZ + 0.135 + 0.02
for i, (r, h) in enumerate([(0.065, 0.05), (0.055, 0.05), (0.045, 0.05)]):
    M.cyl(r=r + 0.012, h=0.014, loc=(0, 0, z + 0.007), material=au, parent=t4, verts=6, bevel=0.003, name="stack_collar%d" % i)
    z += 0.014 + 0.006
    hexseg(r, h, z, OG if i != 1 else smat(1, 0.85, 1.0), t4, "stack%d" % i, r2=r * 0.9)
    z += h + 0.004
STACK_TOP = z
fan(0.62, math.radians(34), 0.25, 0.7, t4, "wide", tilt=-math.radians(4))
M.torus(R=0.22, r=0.008, loc=(0, 0, HZ), material=au, parent=t4, rot=(PI / 2, 0, 0), name="prism_halo_ring")

# ======================= TIER 5: legendary crown =======================
M.cyl(r=0.05, h=0.02, loc=(0, 0, STACK_TOP + 0.01), material=au, parent=t5, verts=6, bevel=0.003, name="crown_seat")
GZ = STACK_TOP + 0.02 + 0.09
M.gem_mesh(0.085, (0, 0, GZ), OG, t5, stretch=1.6, name="crown_gem", rot=(0, 0, 0.3))
M.gem_mesh(0.045, (0, 0, GZ), WHITE, t5, stretch=1.6, name="crown_core")
M.torus(R=0.27, r=0.012, loc=(0, 0, GZ), material=au, parent=t5, rot=(math.radians(12), math.radians(8), 0), name="halo_big")
M.torus(R=0.27, r=0.004, loc=(0, 0, GZ), material=OGL, parent=t5, rot=(math.radians(12), math.radians(8), 0), name="halo_glow")
M.torus(R=0.19, r=0.007, loc=(0, 0, GZ), material=au, parent=t5, rot=(math.radians(-70), 0, math.radians(30)), name="halo_inner")
for k in range(8):
    a = 2 * PI * k / 8
    M.gem_mesh(0.02, (math.cos(a) * 0.27 * math.cos(math.radians(12)), math.sin(a) * 0.27, GZ + 0.27 * math.sin(a) * 0.0), OG if k % 2 else smat(k, 0.9, 1.2), t5, stretch=1.5, name="halo_gem%d" % k)
# many extra long thin spectrum rays (a second, upper and lower fan)
for k, tilt in enumerate((math.radians(10), math.radians(-10))):
    fan(0.85, math.radians(7), 0.4, 1.2, t5, "long%d_" % k, tilt=tilt, bands=7, thick=0.005)
# outer second rainbow arc
for i in range(7):
    arc_tube(0.54 + 0.012 * (6 - i), 0.98 + 0.012 * (6 - i), 0.06, 0.005, smat(i, 0.45, 0.9), t5, "rainbow_outer%d" % i, a0=0.2, a1=PI - 0.2)
# mist ring of gems around the plinth and sparks
for i in range(22):
    a = 2 * PI * i / 22
    M.gem_mesh(0.02 + 0.008 * (i % 2), (math.cos(a) * 0.50, math.sin(a) * 0.50, 0.075 + 0.02 * (i % 2)), OG if i % 2 else smat(i, 0.9, 1.0), t5, stretch=1.4, name="mist%d" % i)
for i in range(46):
    a = rnd.uniform(0, 2 * PI); r = rnd.uniform(0.15, 0.58); z = rnd.uniform(0.25, 1.12)
    c = i % 4
    mt = WHITE if c == 0 else (OGL if c == 1 else smat(i, 1.0, 1.8))
    M.gem_mesh(rnd.uniform(0.008, 0.016), (math.cos(a) * r, math.sin(a) * r, z), mt, t5, stretch=1.6, name="spark%d" % i, rot=(rnd.uniform(0, 3), rnd.uniform(0, 3), 0))

_mt = int(os.environ.get("NETRA_MAXTIER", "5"))
if _mt < 5:  # preview-only: drop higher tiers, write to a scratch name
    for t in (t1, t2, t3, t4, t5)[_mt:]:
        for c in list(t.children_recursive): bpy.data.objects.remove(c, do_unlink=True)
    NAME = "monument_nova_t%d" % _mt
M.finish(NAME, target_z=0.6, dist=2.8)
