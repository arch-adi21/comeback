"""Shared toolkit for Comeback's 3D art. Run inside Blender:  blender --factory-startup -b -P src/<asset>.py
Style bible: MYSTIC FANTASY. Dark aged stone, warm gold trim, glowing gems and runes, soft mist. Chunky, readable
silhouettes (it is viewed small, in a card). Every asset: origin at the base, +Z up in Blender (exporter converts to Y up),
about 1 metre tall, under ~40k triangles, materials from this file only (so the exporter keeps them as UsdPreviewSurface)."""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
OUT = os.path.join(ART, "out")
PREV = os.path.join(ART, "previews")

# ---------- palette ----------
WORLD_COLORS = {
    "atlas": (0.62, 0.38, 0.98), "nova": (1.00, 0.56, 0.18), "orbit": (0.16, 0.86, 0.80),
    "work": (0.30, 0.55, 1.00), "life": (0.55, 0.80, 0.55), "hero": (1.0, 0.82, 0.45),
}

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    s.unit_settings.scale_length = 1.0

# ---------- materials ----------
_mats = {}
def mat(name, base, metallic=0.0, roughness=0.5, emit=None, emit_strength=0.0, alpha=1.0):
    # Blender's USD exporter always writes opacity 1, so translucency is carried in the NAME ("Wing__a62" = 62% opaque)
    # and patched into the file afterwards by lib/fix_alpha.py.
    if alpha < 1.0:
        name = "%s__a%d" % (name, max(1, round(alpha * 100)))
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base[:3], 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = roughness
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit[:3], 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    _mats[name] = m
    return m

def stone(dark=1.0): return mat("Stone", (0.10 * dark, 0.095 * dark, 0.14 * dark), 0.0, 0.85)
def stone_light(): return mat("StoneLight", (0.22, 0.21, 0.27), 0.0, 0.78)
def gold(): return mat("Gold", (1.0, 0.72, 0.26), 1.0, 0.26)
def bronze(): return mat("Bronze", (0.62, 0.40, 0.20), 1.0, 0.40)
def cloth(color): return mat("Cloth_%s" % "_".join("%.2f" % c for c in color), color, 0.0, 0.9)
def gem(world, strength=1.1, alpha=0.92):
    c = WORLD_COLORS[world]
    return mat("Gem_" + world, c, 0.0, 0.08, emit=c, emit_strength=strength, alpha=alpha)
def glow(world, strength=1.5):
    c = WORLD_COLORS[world]
    return mat("Glow_" + world, c, 0.0, 0.5, emit=c, emit_strength=strength)

# ---------- scene helpers ----------
def group(name, parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    if parent: e.parent = parent
    return e

def _finish(o, material, parent, smooth=True, bevel=0.0, name=None):
    if name: o.name = name
    if material: o.data.materials.clear(); o.data.materials.append(material)
    if parent: o.parent = parent
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if bevel > 0:
        m = o.modifiers.new("Bevel", 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'ANGLE'
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.modifier_apply(modifier="Bevel")
    return o

def box(size=(1, 1, 1), loc=(0, 0, 0), material=None, parent=None, bevel=0.01, name=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return _finish(o, material, parent, smooth=False, bevel=bevel, name=name)

def cyl(r=0.1, h=0.2, loc=(0, 0, 0), material=None, parent=None, verts=24, bevel=0.01, name=None, rot=(0, 0, 0), r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, vertices=verts, location=loc, rotation=rot)
    o = bpy.context.object
    return _finish(o, material, parent, smooth=verts > 8, bevel=bevel, name=name)

def sphere(r=0.1, loc=(0, 0, 0), material=None, parent=None, scale=(1, 1, 1), seg=24, name=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2, location=loc)
    o = bpy.context.object; o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    return _finish(o, material, parent, True, 0, name)

def torus(R=0.3, r=0.03, loc=(0, 0, 0), material=None, parent=None, rot=(0, 0, 0), seg=48, minor=12, name=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=seg, minor_segments=minor,
                                     location=loc, rotation=rot)
    return _finish(bpy.context.object, material, parent, True, 0, name)

def gem_mesh(size=0.1, loc=(0, 0, 0), material=None, parent=None, stretch=1.6, name=None, rot=(0, 0, 0)):
    """A faceted double-pointed gem (flat shaded, like cut crystal)."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=size, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = (1, 1, stretch)
    bpy.ops.object.transform_apply(scale=True)
    return _finish(o, material, parent, smooth=False, bevel=0, name=name)

def cone(r=0.1, h=0.3, loc=(0, 0, 0), material=None, parent=None, verts=16, name=None, r2=0.0, rot=(0, 0, 0), bevel=0.0):
    return cyl(r=r, h=h, loc=loc, material=material, parent=parent, verts=verts, name=name, r2=r2, rot=rot, bevel=bevel)

def rune(glyph_seed, size=0.06, loc=(0, 0, 0), material=None, parent=None, rot=(0, 0, 0), name=None):
    """A simple carved rune built from thin bars: a stave plus 2-3 strokes picked from the seed. Looks like Elder Futhark."""
    import random
    rnd = random.Random(glyph_seed)
    bm = bmesh.new()
    t = size * 0.17
    def bar(p0, p1):
        p0 = Vector((p0[0], p0[1], 0)); p1 = Vector((p1[0], p1[1], 0))
        d = p1 - p0; l = d.length
        m = Matrix.Translation((p0 + p1) / 2) @ Matrix.Rotation(math.atan2(d.y, d.x) - math.pi / 2, 4, 'Z')
        bmesh.ops.create_cube(bm, size=1.0, matrix=m @ Matrix.Diagonal((t, l, t, 1)))
    bar((0, -size, 0), (0, size, 0))
    for _ in range(rnd.choice([2, 3])):
        y0 = rnd.uniform(-size, size * 0.4); side = rnd.choice([-1, 1]); dy = rnd.choice([-1, 1]) * size * 0.6
        bar((0, y0), (side * size * 0.6, y0 + dy))
    me = bpy.data.meshes.new("rune"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name or "rune", me)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    if material: me.materials.append(material)
    if parent: o.parent = parent
    return o

def rune_ring(radius=0.3, count=12, size=0.045, z=0.0, material=None, parent=None, tilt=0.0):
    ring = group("runes", parent)
    for i in range(count):
        a = 2 * math.pi * i / count
        rune(i * 7 + 3, size, (math.cos(a) * radius, math.sin(a) * radius, z), material, ring,
             rot=(math.pi / 2 + tilt, 0, a + math.pi / 2), name="rune%02d" % i)
    return ring

def bevel_all(o, w=0.01):
    m = o.modifiers.new("Bevel", 'BEVEL'); m.width = w; m.segments = 2
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Bevel")

def tri_count(root=None):
    n = 0
    dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            n += sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).data.polygons)
    return n

# ---------- export + preview ----------
def export(name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".usdz")
    for o in bpy.context.scene.objects: o.select_set(False)
    bpy.ops.wm.usd_export(filepath=path, export_materials=True, generate_preview_surface=True,
                          convert_orientation=True, export_global_up_selection='Y',
                          export_global_forward_selection='NEGATIVE_Z', export_lights=False, export_cameras=False,
                          triangulate_meshes=True, export_normals=True, export_uvmaps=True, use_instancing=False)
    return path

def render_preview(name, views=((35, 12), (215, 12)), dist=2.6, target_z=0.5, res=900, enabled_tiers=None):
    """Writes previews/<name>_<n>.png from a couple of angles. Used to LOOK at the asset before accepting it."""
    os.makedirs(PREV, exist_ok=True)
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE'
    s.render.resolution_x = s.render.resolution_y = res
    s.render.film_transparent = False
    s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'
    w = bpy.data.worlds.new("w"); w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.03, 0.025, 0.06, 1); bg.inputs[1].default_value = 0.35
    s.world = w
    def light(name, loc, energy, color):
        d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = 2.5; d.color = color
        o = bpy.data.objects.new(name, d); s.collection.objects.link(o); o.location = loc
        c = o.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    tgt = bpy.data.objects.new("tgt", None); s.collection.objects.link(tgt); tgt.location = (0, 0, target_z)
    light("key", (2.5, -2.5, 3.2), 170, (1.0, 0.9, 0.75))
    light("rim", (-3, 2.5, 2.0), 140, (0.55, 0.6, 1.0))
    light("fill", (0, 3, 0.5), 30, (1, 1, 1))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam
    cam.data.lens = 55
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    paths = []
    for i, (az, el) in enumerate(views):
        a = math.radians(az); e = math.radians(el)
        cam.location = (math.cos(a) * dist * math.cos(e), math.sin(a) * dist * math.cos(e), target_z + dist * math.sin(e))
        s.render.filepath = os.path.join(PREV, "%s_%d.png" % (name, i))
        bpy.ops.render.render(write_still=True)
        paths.append(s.render.filepath)
    return paths

def finish(name, **preview_kwargs):
    """Export first (clean scene), then add lights/camera and render previews."""
    p = export(name)
    prev = render_preview(name, **preview_kwargs)
    print("ASSET_OK", name, "tris=%d" % tri_count(), "usdz=%s" % p, "previews=%s" % prev)
