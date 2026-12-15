"""HERO AVATAR v2: "The Wanderer". Epic hooded mystic with cape, spellbook, gem-lantern staff. Faces +Y, ~1 m body, base z=0.
Tiers: 1 body/hood cavity/cape/book/staff/rune circle, 2 gold trim+belt+bracers+cape edging, 3 mantle/pauldrons/runes/sigil/big gem,
4 halo+orbit rings+bright staff, 5 armour+huge wings of light+crown of gems+double halo+sparks+aura.
NOTE: M.* primitives bake location (transform_apply), so rotate-after-create must be done at origin, then set .location.
Debug: HERO_MAXTIER=n builds tiers<=n, previews hero_tN (no export)."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import mystic as M

M.reset()
MAXT = int(os.environ.get("HERO_MAXTIER", "5"))
W = "hero"
root = M.group("hero")
T = {i: M.group("tier%d" % i, root) for i in range(1, 6)}
PI = math.pi

# ---------- materials (saturated) ----------
INDIGO = M.cloth((0.10, 0.06, 0.58))
INDIGO2 = M.cloth((0.20, 0.12, 0.80))
CAPE = M.cloth((0.55, 0.05, 0.60))
CAPE_IN = M.cloth((0.85, 0.15, 0.70))
CAVITY = M.mat("HoodCavity", (0.015, 0.0, 0.05), 0, 1.0, emit=(0.5, 0.1, 0.85), emit_strength=0.07)
WARM = M.cloth((1.0, 0.58, 0.08))
SKIN = M.cloth((1.0, 0.78, 0.58))
BOOT = M.cloth((0.30, 0.14, 0.08))
GEM, GLOW, GOLD, BRONZE = M.gem(W), M.glow(W), M.gold(), M.bronze()
EYE = M.mat("EyeGlow", (1.0, 0.92, 0.65), 0, 0.4, emit=(1.0, 0.9, 0.6), emit_strength=3.0)
GEM_BRIGHT = M.mat("GemBright", M.WORLD_COLORS[W], 0, 0.08, emit=M.WORLD_COLORS[W], emit_strength=2.4, alpha=0.95)
CORE = M.mat("StaffCore", (1.0, 0.95, 0.8), 0, 0.3, emit=(1.0, 0.92, 0.7), emit_strength=5.0)
SHELL = M.mat("GemShell", M.WORLD_COLORS[W], 0, 0.05, emit=M.WORLD_COLORS[W], emit_strength=0.9, alpha=0.5)
WING = M.mat("WingFeather", (1.0, 0.9, 0.6), 0, 0.4, emit=(1.0, 0.85, 0.5), emit_strength=0.7, alpha=0.62)
WING2 = M.mat("WingFeather2", (1.0, 0.55, 0.9), 0, 0.4, emit=(1.0, 0.5, 0.85), emit_strength=0.6, alpha=0.55)
HALO = M.mat("HaloGlow", (1.0, 0.75, 0.3), 0, 0.4, emit=(1.0, 0.75, 0.32), emit_strength=0.9)
AURA = M.mat("AuraDisc", (1.0, 0.8, 0.45), 0, 0.5, emit=(1.0, 0.78, 0.4), emit_strength=0.3, alpha=0.07)
PAGE = M.mat("BookPage", (1.0, 0.85, 0.5), 0, 0.5, emit=(1.0, 0.8, 0.45), emit_strength=0.7)
VIOLET_GLOW = M.mat("VioletGlow", (0.7, 0.3, 1.0), 0, 0.4, emit=(0.7, 0.3, 1.0), emit_strength=1.4)

# ---------- helpers ----------
def lathe(profile, verts=32, mat=None, parent=None, name="lathe", wobble=0.0, folds=7):
    bm = bmesh.new(); rings = []
    zmin, zmax = profile[0][0], profile[-1][0]
    for z, r in profile:
        k = 1 - (z - zmin) / (zmax - zmin)
        rings.append([bm.verts.new((math.cos(2 * PI * i / verts) * r * (1 + wobble * k * math.sin(folds * 2 * PI * i / verts)),
                                    math.sin(2 * PI * i / verts) * r * (1 + wobble * k * math.sin(folds * 2 * PI * i / verts)), z))
                      for i in range(verts)])
    for j in range(len(rings) - 1):
        for i in range(verts):
            bm.faces.new((rings[j][i], rings[j][(i + 1) % verts], rings[j + 1][(i + 1) % verts], rings[j + 1][i]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(bm, name, mat, parent)

def mesh_obj(bm, name, mat, parent, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = smooth
    me.materials.append(mat); o.parent = parent
    return o

def solidify(o, th, offset=0.0):
    m = o.modifiers.new("Solid", 'SOLIDIFY'); m.thickness = th; m.offset = offset
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Solid")

def between(p0, p1, r0, r1, mat, parent, name=None, verts=16, bevel=0.0):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    return M.cyl(r=r0, h=d.length, loc=tuple((p0 + p1) / 2), material=mat, parent=parent, verts=verts, bevel=bevel,
                 name=name, rot=tuple(d.to_track_quat('Z', 'Y').to_euler()), r2=r1)

def ellipsoid(size, loc, mat, parent, seg=12, name=None, rot=None):
    """rot (euler) is applied about the ellipsoid's own centre."""
    o = M.sphere(r=1.0, loc=(0, 0, 0), material=mat, parent=parent, scale=size, seg=seg, name=name)
    if rot is not None: o.rotation_euler = rot
    o.location = loc
    return o

def lerp(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
def ring_rune(i, R, y, z, size, mat, parent, cnt, a0=0.0, k=0.035):
    a = 2 * PI * i / cnt + a0
    return M.rune(i * 7 + 3, size, (math.cos(a) * (R + k), y, z + math.sin(a) * (R + k)), mat, parent, rot=(PI / 2, -a, 0), name="halo_rune")

# ---------- layout ----------
FOOT = 0.075
SX, SY = 0.27, 0.16
ROBE = [(0.07, 0.25), (0.10, 0.238), (0.20, 0.205), (0.30, 0.172), (0.40, 0.148), (0.50, 0.135),
        (0.57, 0.135), (0.62, 0.115), (0.66, 0.07)]
def robe_r(z):
    for (z0, r0), (z1, r1) in zip(ROBE, ROBE[1:]):
        if z0 <= z <= z1: return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return ROBE[-1][1]
HEAD = (0, 0.0, 0.76)
ARMS = {+1: ((0.150, 0.0, 0.575), (SX - 0.01, SY - 0.02, 0.47)),
        -1: ((-0.150, 0.0, 0.575), (-0.215, 0.17, 0.43))}
BOOK = (-0.22, 0.20, 0.64)

# cape grid
CZ0, CZ1, NV, NU, THMAX = 0.645, 0.09, 14, 24, 1.2
def cape_r(z): return robe_r(max(z, 0.07)) + 0.035 + 0.075 * (1 - (z - CZ1) / (CZ0 - CZ1)) ** 1.6
def cape_pt(i, j, off=0.0):
    t = i / NV; z = CZ0 + (CZ1 - CZ0) * t
    th = -THMAX + 2 * THMAX * j / NU
    z += 0.05 * (th / THMAX) ** 2 * t
    r = cape_r(z) + off + 0.012 * t * math.sin(7 * th + 3 * t)
    ang = -PI / 2 + th * (1 + 0.15 * t)
    return (math.cos(ang) * r, math.sin(ang) * r, z)
def cape_mesh(i0, i1, j0, j1, thick, mat, parent, name, off=0.0):
    bm = bmesh.new(); vs = {}
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1): vs[i, j] = bm.verts.new(cape_pt(i, j, off))
    for i in range(i0, i1):
        for j in range(j0, j1): bm.faces.new((vs[i, j], vs[i, j + 1], vs[i + 1, j + 1], vs[i + 1, j]))
    o = mesh_obj(bm, name, mat, parent); solidify(o, thick); return o

# ================= TIER 1 =================
t = T[1]
M.cyl(r=0.38, h=0.05, loc=(0, 0, 0.025), material=M.stone(), parent=t, verts=48, bevel=0.012, name="plinth")
M.cyl(r=0.35, h=0.025, loc=(0, 0, 0.0625), material=M.stone_light(), parent=t, verts=48, bevel=0.008, name="plinth_top")
M.torus(R=0.335, r=0.006, loc=(0, 0, 0.077), material=GLOW, parent=t, seg=64, minor=6, name="circle_out")
M.torus(R=0.285, r=0.006, loc=(0, 0, 0.077), material=GLOW, parent=t, seg=64, minor=6, name="circle_in")
for i in range(16):
    a = 2 * PI * i / 16
    M.rune(i * 5 + 2, 0.02, (math.cos(a) * 0.31, math.sin(a) * 0.31, 0.077), GLOW, t, rot=(0, 0, a), name="circle_rune")
lathe(ROBE, 36, INDIGO, t, "robe", wobble=0.035)
for s in (-1, 1):
    ellipsoid((0.05, 0.075, 0.04), (s * 0.075, 0.19, FOOT + 0.025), BOOT, t, name="boot")
# cape (back cloak)
cape_mesh(0, NV, 0, NU, 0.012, CAPE, t, "cape")
M.torus(R=0.115, r=0.04, loc=(0, 0, 0.615), material=WARM, parent=t, seg=32, minor=10, name="scarf")
ellipsoid((0.03, 0.012, 0.11), (0.06, 0.145, 0.52), WARM, t, name="scarf_tail")
# hood with real cavity
HC = (0, 0.0, 0.76); HS = (0.175, 0.185, 0.19)
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=22, radius=1.0)
for v in bm.verts: v.co = Vector((v.co.x * HS[0] + HC[0], v.co.y * HS[1] + HC[1], v.co.z * HS[2] + HC[2]))
kill = [f for f in bm.faces if f.calc_center_median().y > 0.07 and f.calc_center_median().x ** 2 + (f.calc_center_median().z - 0.755) ** 2 < 0.105 ** 2]
bmesh.ops.delete(bm, geom=kill, context='FACES')
hood = mesh_obj(bm, "hood", INDIGO2, t); solidify(hood, 0.014, 1.0 * -1)
SH_C = (0, 0.0, 0.755); SH_S = (0.15, 0.12, 0.17)
ellipsoid(SH_S, SH_C, CAVITY, t, seg=28, name="hood_cavity")
def shell_y(x, z):
    q = 1 - (x / SH_S[0]) ** 2 - ((z - SH_C[2]) / SH_S[2]) ** 2
    return SH_C[1] + SH_S[1] * math.sqrt(max(q, 0))
M.cone(r=0.10, h=0.20, loc=(0, -0.13, 0.91), material=INDIGO2, parent=t, verts=20, bevel=0, name="hood_tip", rot=(0.95, 0, 0))
M.torus(R=0.113, r=0.026, loc=(0, 0.125, 0.755), material=INDIGO2, parent=t, rot=(PI / 2, 0, 0), seg=40, minor=10, name="hood_rim")
for s in (-1, 1):   # big glowing eyes, slightly tilted for a cheerful/determined look
    x, z = s * 0.042, 0.775
    ellipsoid((0.018, 0.009, 0.029), (x, shell_y(x, z) + 0.004, z), EYE, t, seg=14, name="eye", rot=(0, s * 0.28, 0))
for k in range(7):  # warm smile of light
    x = -0.03 + 0.01 * k; z = 0.716 + 18 * (x * x)
    ellipsoid((0.0058, 0.006, 0.0058), (x, shell_y(x, z) + 0.003, z), EYE, t, seg=8, name="smile")
# arms, hands
for s, (sh, hd) in ARMS.items():
    M.sphere(r=0.058, loc=sh, material=INDIGO, parent=t, name="shoulder")
    between(sh, hd, 0.055, 0.075, INDIGO, t, name="sleeve")
    M.sphere(r=0.056, loc=hd, material=SKIN, parent=t, scale=(1, 1, 0.9), name="hand")
    M.sphere(r=0.022, loc=(hd[0] - s * 0.03, hd[1] + 0.04, hd[2] + 0.02), material=SKIN, parent=t, name="thumb")
# floating spellbook above left hand
bx, by, bz = BOOK; ba = 0.5
for s in (-1, 1):
    M.box((0.085, 0.012, 0.11), (bx + s * 0.04 * math.cos(ba) * 1.0, by + 0.04 * math.sin(ba), bz), INDIGO2, t, bevel=0.004,
          rot=(0, 0, s * ba), name="book_cover")
    M.box((0.075, 0.004, 0.10), (bx + s * 0.04 * math.cos(ba), by + 0.04 * math.sin(ba) + 0.009, bz), PAGE, t, bevel=0.001,
          rot=(0, 0, s * ba), name="book_page")
M.cyl(r=0.008, h=0.115, loc=(bx, by, bz), material=GOLD, parent=t, verts=10, name="book_spine")
M.torus(R=0.045, r=0.004, loc=(bx, by + 0.02, bz - 0.09), material=GLOW, parent=t, seg=24, minor=6, name="book_ring")
for k, (dx, dz) in enumerate([(-0.03, 0.09), (0.02, 0.12), (0.05, 0.08)]):
    M.gem_mesh(size=0.009, loc=(bx + dx, by + 0.02, bz + dz), material=GLOW, parent=t, name="book_spark")
# staff
between((SX, SY, FOOT), (SX, SY, 0.97), 0.017, 0.017, BRONZE, t, name="staff", verts=12)
M.cone(r=0.045, h=0.07, loc=(SX, SY, 0.985), material=BRONZE, parent=t, verts=12, r2=0.015, name="staff_cup")
M.gem_mesh(size=0.04, loc=(SX, SY, 1.04), material=GEM, parent=t, stretch=1.5, name="staff_gem")

# ================= TIER 2 =================
if MAXT >= 2:
    t = T[2]
    M.torus(R=robe_r(0.09) + 0.004, r=0.018, loc=(0, 0, 0.09), material=GOLD, parent=t, seg=48, minor=10, name="hem_trim")
    M.torus(R=0.113, r=0.012, loc=(0, 0.15, 0.755), material=GOLD, parent=t, rot=(PI / 2, 0, 0), seg=40, minor=8, name="hood_trim")
    M.torus(R=0.145, r=0.016, loc=(0, 0, 0.60), material=GOLD, parent=t, seg=36, minor=8, name="collar")
    M.cyl(r=robe_r(0.40) + 0.008, h=0.05, loc=(0, 0, 0.40), material=INDIGO2, parent=t, verts=36, bevel=0.004, name="belt")
    M.box((0.08, 0.024, 0.065), (0, robe_r(0.40) + 0.012, 0.40), GOLD, t, bevel=0.008, name="buckle")
    M.gem_mesh(size=0.024, loc=(0, robe_r(0.40) + 0.03, 0.40), material=GEM, parent=t, stretch=1.3, rot=(PI / 2, 0, 0), name="buckle_gem")
    for s, (sh, hd) in ARMS.items():
        between(lerp(sh, hd, 0.6), lerp(sh, hd, 0.9), 0.055 + 0.012 + 0.009, 0.055 + 0.018 + 0.011, GOLD, t, name="bracer", verts=16, bevel=0.004)
        M.gem_mesh(size=0.013, loc=tuple(Vector(lerp(sh, hd, 0.75)) + Vector((s * 0.0, 0.0, 0.07))), material=GEM, parent=t, name="bracer_gem")
        M.sphere(r=0.02, loc=(s * 0.095, 0.095, 0.585), material=GOLD, parent=t, name="clasp")  # cape clasp
    cape_mesh(NV - 1, NV, 0, NU, 0.02, GOLD, t, "cape_hem", off=0.003)
    cape_mesh(0, NV, 0, 1, 0.02, GOLD, t, "cape_edge_l", off=0.003)
    cape_mesh(0, NV, NU - 1, NU, 0.02, GOLD, t, "cape_edge_r", off=0.003)

# ================= TIER 3 =================
if MAXT >= 3:
    t = T[3]
    M.cyl(r=0.235, h=0.095, loc=(0, 0, 0.60), material=INDIGO2, parent=t, verts=32, r2=0.125, bevel=0, name="mantle")
    M.torus(R=0.22, r=0.015, loc=(0, 0, 0.555), material=GOLD, parent=t, seg=40, minor=8, name="mantle_trim")
    for s in (-1, 1):
        ellipsoid((0.125, 0.11, 0.055), (s * 0.18, 0.0, 0.645), M.stone_light(), t, seg=16, name="pauldron_lo")
        M.torus(R=0.11, r=0.013, loc=(s * 0.18, 0.0, 0.625), material=GOLD, parent=t, seg=24, minor=8, name="pauldron_trim")
        ellipsoid((0.085, 0.075, 0.05), (s * 0.18, 0.0, 0.69), GOLD, t, seg=16, name="pauldron_hi")
        ellipsoid((0.055, 0.05, 0.04), (s * 0.18, 0.0, 0.725), M.stone(), t, seg=14, name="pauldron_top")
        M.cone(r=0.026, h=0.11, loc=(s * 0.215, 0.0, 0.75), material=GOLD, parent=t, verts=10, name="pauldron_spike", rot=(0, s * 0.5, 0))
        M.gem_mesh(size=0.02, loc=(s * 0.18, 0.075, 0.675), material=GEM, parent=t, stretch=1.2, name="pauldron_gem")
    for i, (x, z) in enumerate([(0, 0.30), (-0.06, 0.22), (0.06, 0.22), (0, 0.15)]):
        M.rune(11 + i * 5, 0.026, (x, robe_r(z) + 0.004, z), GLOW, t, rot=(PI / 2, 0, 0), name="cloak_rune")
    M.rune_ring(radius=robe_r(0.145) + 0.004, count=14, size=0.026, z=0.145, material=GLOW, parent=t)
    # cape sigil
    sy = -(cape_r(0.40) + 0.014)
    M.torus(R=0.085, r=0.007, loc=(0, sy, 0.38), material=GLOW, parent=t, rot=(PI / 2, 0, 0), seg=40, minor=6, name="sigil_ring")
    M.torus(R=0.05, r=0.005, loc=(0, sy - 0.003, 0.38), material=VIOLET_GLOW, parent=t, rot=(PI / 2, 0, 0), seg=32, minor=6, name="sigil_ring2")
    M.gem_mesh(size=0.03, loc=(0, sy - 0.006, 0.38), material=GEM, parent=t, stretch=1.6, rot=(PI / 2, 0, 0), name="sigil_gem")
    for i in range(6):
        a = 2 * PI * i / 6
        M.rune(i * 3 + 1, 0.016, (math.cos(a) * 0.065, sy - 0.003, 0.38 + math.sin(a) * 0.065), VIOLET_GLOW, t, rot=(PI / 2, -a, 0), name="sigil_rune")
    for k in range(4):
        a = k * PI / 2
        between((0, sy, 0.38 + 0.085), (0, sy, 0.38 + 0.12), 0.006, 0.001, GLOW, t, verts=6) if False else None
    # bigger staff gem
    M.gem_mesh(size=0.08, loc=(SX, SY, 1.08), material=SHELL, parent=t, stretch=1.45, name="staff_gem_big")
    for k in range(4):
        a = k * PI / 2 + PI / 4
        between((SX + math.cos(a) * 0.055, SY + math.sin(a) * 0.055, 1.02), (SX + math.cos(a) * 0.02, SY + math.sin(a) * 0.02, 1.17),
                0.008, 0.002, GOLD, t, name="claw", verts=8)
    # book gets orbiting runes
    for i in range(5):
        a = 2 * PI * i / 5
        M.rune(i * 9 + 4, 0.016, (BOOK[0] + math.cos(a) * 0.1, BOOK[1] + 0.03, BOOK[2] + 0.1 + math.sin(a) * 0.05), GLOW, t, rot=(PI / 2, 0, a), name="book_rune")

# ================= TIER 4 =================
if MAXT >= 4:
    t = T[4]
    HY, HZ = -0.34, 0.68
    M.torus(R=0.40, r=0.011, loc=(0, HY, HZ), material=HALO, parent=t, rot=(PI / 2, 0, 0), seg=72, minor=8, name="halo_in")
    M.torus(R=0.47, r=0.008, loc=(0, HY, HZ), material=GOLD, parent=t, rot=(PI / 2, 0, 0), seg=72, minor=8, name="halo_out")
    for i in range(16): ring_rune(i, 0.40, HY, HZ, 0.026, GLOW, t, 16, 0.1, 0.035)
    for i in range(4):
        a = 2 * PI * i / 4 + PI / 4
        M.gem_mesh(size=0.035, loc=(math.cos(a) * 0.435, HY, HZ + math.sin(a) * 0.435), material=GEM, parent=t, stretch=1.5, rot=(0, -a + PI / 2, 0), name="halo_gem")
    for tilt, ph in ((0.55, 0.0), (-0.55, 1.0)):   # tilted orbit rings with gems
        M.torus(R=0.50, r=0.005, loc=(0, 0, 0.58), material=VIOLET_GLOW, parent=t, rot=(tilt, 0, 0), seg=72, minor=6, name="orbit_ring")
        for k in range(3):
            a = 2 * PI * k / 3 + ph
            M.gem_mesh(size=0.03, loc=(math.cos(a) * 0.5, math.sin(a) * 0.5 * math.cos(tilt), 0.58 + math.sin(a) * 0.5 * math.sin(tilt)),
                       material=GEM, parent=t, stretch=1.5, name="orbit_gem")
    M.sphere(r=0.036, loc=(SX, SY, 1.08), material=CORE, parent=t, seg=16, name="staff_core")
    M.gem_mesh(size=0.055, loc=(SX, SY, 1.08), material=GEM_BRIGHT, parent=t, stretch=1.4, name="staff_gem_bright")
    for z in (0.62, 0.74, 0.86):
        M.torus(R=0.028, r=0.007, loc=(SX, SY, z), material=GLOW, parent=t, seg=20, minor=6, name="staff_ring")
    M.gem_mesh(size=0.024, loc=(SX, SY, 1.19), material=GLOW, parent=t, stretch=1.8, name="staff_tip")
    # glowing ground ring bigger
    M.torus(R=0.355, r=0.005, loc=(0, 0, 0.078), material=VIOLET_GLOW, parent=t, seg=64, minor=6, name="ground_ring4")

# ================= TIER 5 =================
if MAXT >= 5:
    t = T[5]
    # --- armour
    ellipsoid((0.115, 0.055, 0.105), (0, 0.128, 0.515), GOLD, t, seg=16, name="breastplate")
    M.gem_mesh(size=0.03, loc=(0, 0.178, 0.52), material=GEM_BRIGHT, parent=t, stretch=1.4, rot=(PI / 2, 0, 0), name="chest_gem")
    M.torus(R=0.12, r=0.02, loc=(0, 0, 0.625), material=GOLD, parent=t, seg=36, minor=8, name="gorget")
    for i in range(9):
        p = (i - 4) / 4 * 1.25
        r = robe_r(0.33) + 0.012
        M.box((0.055, 0.012, 0.11 - 0.012 * abs(i - 4)), (math.sin(p) * r, math.cos(p) * r, 0.31), GOLD, t, bevel=0.004, rot=(0, 0, -p), name="tasset")
    for s in (-1, 1):
        M.cone(r=0.04, h=0.19, loc=(s * 0.27, 0.0, 0.76), material=GOLD, parent=t, verts=10, name="shoulder_fin", rot=(0, s * 0.85, 0))
        M.gem_mesh(size=0.022, loc=(s * 0.19, 0.0, 0.775), material=GEM_BRIGHT, parent=t, name="shoulder_gem")
        M.sphere(r=0.025, loc=(s * 0.215, 0.07, 0.34), material=GOLD, parent=t, name="")  # belt studs
    # --- huge wings of light
    def feather(root_p, d, length, width, mat, parent):
        d = Vector(d).normalized()
        yv = Vector((0, 1, 0)); yv = (yv - d * yv.dot(d)).normalized(); xv = yv.cross(d)
        e = ellipsoid((width, 0.008, length / 2), (0, 0, 0), mat, parent, seg=10, name="feather")
        e.rotation_euler = Matrix((xv, yv, d)).transposed().to_euler()
        e.location = Vector(root_p) + d * length / 2
    LAY = [(1.00, 0.050, 0.00, 9, 0, 84, WING), (0.82, 0.045, 0.02, 8, 8, 78, WING2),
           (0.62, 0.040, 0.04, 7, 16, 72, WING), (0.42, 0.035, 0.06, 6, 24, 66, WING2)]
    for s in (-1, 1):
        rp = (s * 0.10, -0.20, 0.66)
        for (lk, wid, yo, n, a0, a1, mat) in LAY:
            for i in range(n):
                f = i / (n - 1); phi = math.radians(a0 + (a1 - a0) * f)
                feather((rp[0], rp[1] - yo, rp[2]), (s * math.cos(phi), -0.2, math.sin(phi)), (0.45 + 0.35 * (1 - f)) * lk, wid, mat, t)
        between(rp, (s * 0.42, -0.30, 1.0), 0.02, 0.012, GOLD, t, name="wing_spar", verts=10)
        M.gem_mesh(size=0.03, loc=(s * 0.42, -0.30, 1.0), material=GEM_BRIGHT, parent=t, name="wing_gem")
        M.gem_mesh(size=0.04, loc=(s * 0.1, -0.2, 0.68), material=GEM_BRIGHT, parent=t, name="wing_root_gem")
    # --- crown of gems
    M.torus(R=0.15, r=0.013, loc=(0, 0.0, 0.89), material=GOLD, parent=t, seg=40, minor=8, name="crown_band")
    for k in range(9):
        a = 2 * PI * k / 9 + PI / 2
        big = k == 0
        M.cone(r=0.014, h=0.085 if big else 0.055, loc=(math.cos(a) * 0.15, math.sin(a) * 0.15, 0.89 + (0.042 if big else 0.028)), material=GOLD, parent=t, verts=8, name="crown_spike")
        M.gem_mesh(size=0.017 if not big else 0.026, loc=(math.cos(a) * 0.15, math.sin(a) * 0.15, 0.89 + (0.095 if big else 0.07)), material=GEM_BRIGHT, parent=t, name="crown_gem")
    # --- outer double halo
    HY, HZ = -0.40, 0.68
    for R, r_, m in ((0.56, 0.012, HALO), (0.63, 0.009, GOLD), (0.50, 0.005, VIOLET_GLOW)):
        M.torus(R=R, r=r_, loc=(0, HY, HZ), material=m, parent=t, rot=(PI / 2, 0, 0), seg=96, minor=8, name="halo2")
    for i in range(28): ring_rune(i, 0.56, HY, HZ, 0.03, GLOW, t, 28, 0.0, 0.035)
    for i in range(10):
        a = 2 * PI * i / 10 + 0.2
        M.gem_mesh(size=0.036, loc=(math.cos(a) * 0.595, HY, HZ + math.sin(a) * 0.595), material=GEM, parent=t, stretch=1.5, rot=(0, -a + PI / 2, 0), name="halo2_gem")
    # --- aura disc
    M.cyl(r=0.72, h=0.004, loc=(0, -0.47, HZ), material=AURA, parent=t, verts=64, bevel=0, rot=(PI / 2, 0, 0), name="aura_disc")
    # --- drifting sparks
    rnd = random.Random(7)
    for i in range(44):
        a = rnd.uniform(0, 2 * PI); r = rnd.uniform(0.3, 0.68); z = rnd.uniform(0.1, 1.25)
        M.gem_mesh(size=rnd.uniform(0.008, 0.017), loc=(math.cos(a) * r, math.sin(a) * r * 0.9, z), material=GEM if i % 2 else GLOW,
                   parent=t, stretch=1.5, name="spark")

# ---------- finish ----------
if MAXT < 5:
    M.render_preview("hero_t%d" % MAXT, views=((65, 10), (235, 12)), dist=2.6 if MAXT > 1 else 1.7, target_z=0.55 if MAXT > 1 else 0.6)
    print("DEBUG_OK tris=%d" % M.tri_count())
else:
    M.finish("hero", dist=2.8, target_z=0.62, views=((65, 12), (235, 12)))
