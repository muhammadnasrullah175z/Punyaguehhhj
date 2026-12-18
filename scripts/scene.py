# Railroad Spike – 5s cinematic test (2D characters in a procedural 3D world)
# Run: blender -b -P scripts/scene.py -- --out OUT_DIR --start 1 --end 150 [--samples 40] [--scale 100]
import bpy, bmesh, math, random, sys, os, argparse
import numpy as np
from mathutils import Vector, Matrix, Euler, noise

argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--out", default="out"); ap.add_argument("--start", type=int, default=1)
ap.add_argument("--end", type=int, default=150); ap.add_argument("--samples", type=int, default=12)
ap.add_argument("--scale", type=int, default=100); ap.add_argument("--norender", action="store_true")
ap.add_argument("--save-blend", action="store_true")
A = ap.parse_args(argv)
OUT = os.path.abspath(A.out); TEX = os.path.join(OUT, "tex"); os.makedirs(TEX, exist_ok=True)
random.seed(7); np.random.seed(7)
FPS, NF = 30, 150

# ---------------------------------------------------------------- reset
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
col_main = sc.collection

def link(o, c=None): (c or col_main).objects.link(o); return o
def ease(x): x = min(max(x, 0.0), 1.0); return x*x*(3-2*x)
def ease_in(x): x = min(max(x, 0.0), 1.0); return x*x*x
def ease_out(x): x = min(max(x, 0.0), 1.0); return 1-(1-x)**3
def lerp(a, b, t): return a+(b-a)*t
def lerp2(a, b, t): return (lerp(a[0], b[0], t), lerp(a[1], b[1], t))

# ---------------------------------------------------------------- materials
def mat_principled(name, color, rough=0.8, metal=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Specular IOR Level"].default_value = spec
    return m

def mat_varied(name, c1, c2, rough=0.8, scale=6.0, bump=0.3, metal=0.0, per_object=True, grain=False):
    """Procedural material: noise colour variation + per-object random tint + bump."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 3
    src = tc.outputs["Object"]
    if grain:
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 8, 1)
        L.new(tc.outputs["Object"], mp.inputs["Vector"]); src = mp.outputs["Vector"]
    L.new(src, nz.inputs["Vector"])
    fac = nz.outputs["Fac"]
    if per_object:
        oi = N.new("ShaderNodeObjectInfo"); ad = N.new("ShaderNodeMath"); ad.operation = "ADD"
        mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 0.5
        L.new(oi.outputs["Random"], mu.inputs[0]); L.new(nz.outputs["Fac"], ad.inputs[0]); L.new(mu.outputs[0], ad.inputs[1])
        fac = ad.outputs[0]
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[0].color = (*c1, 1)
    cr.color_ramp.elements[1].position = 0.9; cr.color_ramp.elements[1].color = (*c2, 1)
    L.new(fac, cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = scale*5
    L.new(src, nz2.inputs["Vector"]); L.new(nz2.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def mat_strata(name):
    """Layered canyon rock: bands along world Z distorted by noise."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.92
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.05; nz.inputs["Detail"].default_value = 2
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mz = N.new("ShaderNodeMath"); mz.operation = "MULTIPLY_ADD"; mz.inputs[1].default_value = 10.0
    L.new(nz.outputs["Fac"], mz.inputs[0]); L.new(sep.outputs["Z"], mz.inputs[2])
    sc_ = N.new("ShaderNodeMath"); sc_.operation = "MULTIPLY"; sc_.inputs[1].default_value = 0.22
    L.new(mz.outputs[0], sc_.inputs[0])
    fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"; L.new(sc_.outputs[0], fr.inputs[0])
    cr = N.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
    cols = [(0.0, (0.42, 0.09, 0.04)), (0.22, (0.62, 0.17, 0.06)), (0.38, (0.80, 0.36, 0.12)),
            (0.5, (0.74, 0.36, 0.16)), (0.62, (0.58, 0.16, 0.07)), (0.8, (0.72, 0.28, 0.10)), (1.0, (0.45, 0.10, 0.05))]
    el[0].position, el[0].color = cols[0][0], (*cols[0][1], 1)
    el[1].position, el[1].color = cols[-1][0], (*cols[-1][1], 1)
    for p, c in cols[1:-1]:
        e = el.new(p); e.color = (*c, 1)
    L.new(fr.outputs[0], cr.inputs["Fac"])
    # dark crevice tint by fine noise
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 0.7; nz2.inputs["Detail"].default_value = 4; nz2.inputs["Roughness"].default_value = 0.65
    L.new(tc.outputs["Object"], nz2.inputs["Vector"])
    mix = N.new("ShaderNodeMixRGB"); mix.blend_type = "MULTIPLY"; mix.inputs["Fac"].default_value = 0.22
    L.new(cr.outputs["Color"], mix.inputs[1]); L.new(nz2.outputs["Fac"], mix.inputs[2])
    # angular rock facets + dark cracks (voronoi)
    vo = N.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 0.3
    vmp = N.new("ShaderNodeMapping"); vmp.inputs["Scale"].default_value = (1.0, 1.0, 2.6)
    L.new(tc.outputs["Object"], vmp.inputs["Vector"]); L.new(vmp.outputs["Vector"], vo.inputs["Vector"])
    crk = N.new("ShaderNodeValToRGB"); crk.color_ramp.elements[0].position = 0.0; crk.color_ramp.elements[0].color = (0.45, 0.25, 0.18, 1)
    crk.color_ramp.elements[1].position = 0.018; crk.color_ramp.elements[1].color = (1, 1, 1, 1)
    L.new(vo.outputs["Distance"], crk.inputs["Fac"])
    vf = N.new("ShaderNodeTexVoronoi"); vf.inputs["Scale"].default_value = 0.45; L.new(tc.outputs["Object"], vf.inputs["Vector"])
    mix2 = N.new("ShaderNodeMixRGB"); mix2.blend_type = "OVERLAY"; mix2.inputs["Fac"].default_value = 0.12
    L.new(mix.outputs[0], mix2.inputs[1]); L.new(vf.outputs["Color"], mix2.inputs[2])
    mix3 = N.new("ShaderNodeMixRGB"); mix3.blend_type = "MULTIPLY"; mix3.inputs["Fac"].default_value = 1.0
    L.new(mix2.outputs[0], mix3.inputs[1]); L.new(crk.outputs["Color"], mix3.inputs[2])
    L.new(mix3.outputs[0], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35
    bp2 = N.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 0.3; bp2.inputs["Distance"].default_value = 0.3
    L.new(vo.outputs["Distance"], bp2.inputs["Height"])
    L.new(nz2.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], bp2.inputs["Normal"]); L.new(bp2.outputs["Normal"], b.inputs["Normal"])
    return m

def mat_flat(name, img=None, color=(0, 0, 0)):
    """2D cel material: flat colour to camera rays, opaque diffuse to shadow rays,
    alpha from texture -> looks 2D but casts real shadows into the 3D set."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N["Principled BSDF"]); out = N["Material Output"]
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.46  # = 2**0.55 cancels exposure -> exact flat colours
    df = N.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (0.05, 0.05, 0.05, 1)
    lp = N.new("ShaderNodeLightPath")
    mx = N.new("ShaderNodeMixShader"); L.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    L.new(df.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    tr = N.new("ShaderNodeBsdfTransparent"); mx2 = N.new("ShaderNodeMixShader")
    L.new(tr.outputs[0], mx2.inputs[1]); L.new(mx.outputs[0], mx2.inputs[2]); L.new(mx2.outputs[0], out.inputs[0])
    if img is not None:
        t = N.new("ShaderNodeTexImage"); t.image = img; t.interpolation = "Cubic"; t.extension = "CLIP"
        L.new(t.outputs["Color"], em.inputs["Color"]); L.new(t.outputs["Alpha"], mx2.inputs[0])
        m["tex_node"] = t.name
    else:
        em.inputs["Color"].default_value = (*color, 1); mx2.inputs[0].default_value = 1.0
    m.blend_method = "HASHED" if hasattr(m, "blend_method") else None
    return m

# ---------------------------------------------------------------- mesh helpers
def box(name, size, loc, mat=None, rot=(0, 0, 0), bevel=0.0, coll=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        md = o.modifiers.new("bev", "BEVEL"); md.width = bevel; md.segments = 2
    if mat: o.data.materials.append(mat)
    if coll: move_to(o, coll)
    return o

def cyl(name, r, depth, loc, mat=None, rot=(0, 0, 0), verts=24, coll=None, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.active_object; o.name = name
    if smooth: bpy.ops.object.shade_smooth()
    if mat: o.data.materials.append(mat)
    if coll: move_to(o, coll)
    return o

def sphere(name, r, loc, mat=None, sub=3, scale=(1, 1, 1), coll=None):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, location=loc, subdivisions=sub)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    bpy.ops.object.shade_smooth()
    if mat: o.data.materials.append(mat)
    if coll: move_to(o, coll)
    return o

def move_to(o, coll):
    for c in o.users_collection: c.objects.unlink(o)
    coll.objects.link(o)

def new_coll(name, parent=None):
    c = bpy.data.collections.new(name); (parent or col_main).children.link(c); return c

def mesh_from_grid(name, X, Y, Z, mat):
    ny, nx = Z.shape
    verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    idx = np.arange(nx*ny).reshape(ny, nx)
    faces = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], 1)
    me = bpy.data.meshes.new(name); me.from_pydata(verts.tolist(), [], faces.tolist()); me.update()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); link(o); me.materials.append(mat); return o

def rock_mesh(name, r, seed, coll, mat):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=2, location=(0, 0, -100))
    o = bpy.context.active_object; o.name = name
    rnd = random.Random(seed)
    for v in o.data.vertices:
        n = noise.noise(v.co*3.0 + Vector((seed, seed*2, 0)))
        v.co *= 1.0 + 0.35*n
        v.co.z *= 0.6
    o.data.update(); bpy.ops.object.shade_smooth()
    o.data.materials.append(mat); move_to(o, coll); o.location = (0, 0, 0); return o

# ================================================================ WORLD / LIGHT
world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; wl = world.node_tree.links
sky = wn.new("ShaderNodeTexSky"); sky.sky_type = "NISHITA"; sky.sun_disc = False
sky.sun_elevation = math.radians(16); sky.sun_rotation = math.radians(150); sky.air_density = 1.2; sky.dust_density = 2.5
wn["Background"].inputs["Strength"].default_value = 0.32
wl.new(sky.outputs[0], wn["Background"].inputs[0])

sun_dir = Vector((0.45, -0.75, 0.42)).normalized()
sund = bpy.data.lights.new("Sun", "SUN"); sund.energy = 5.4; sund.color = (1.0, 0.80, 0.58); sund.angle = math.radians(1.2)
sun = bpy.data.objects.new("Sun", sund); link(sun)
sun.rotation_euler = sun_dir.to_track_quat("Z", "Y").to_euler()
# warm bounce fill from canyon wall
filld = bpy.data.lights.new("Bounce", "SUN"); filld.energy = 0.6; filld.color = (1.0, 0.55, 0.35); filld.angle = math.radians(20)
fill = bpy.data.objects.new("Bounce", filld); link(fill)
fill.rotation_euler = Vector((-0.2, 0.9, 0.25)).normalized().to_track_quat("Z", "Y").to_euler()

# ================================================================ TERRAIN
env = new_coll("Environment")
m_sand = mat_varied("Sand", (0.62, 0.36, 0.18), (0.86, 0.60, 0.36), rough=0.95, scale=0.6, bump=0.25, per_object=False)
nx, ny = 260, 120
xs = np.linspace(-170, 60, nx); ys = np.linspace(-14, 11, ny)
X, Y = np.meshgrid(xs, ys); Z = np.zeros_like(X)
for j in range(ny):
    for i in range(nx):
        Z[j, i] = 0.35*noise.noise(Vector((X[j, i]*0.05, Y[j, i]*0.05, 0.3))) + 0.08*noise.noise(Vector((X[j, i]*0.4, Y[j, i]*0.4, 2)))
Z *= np.clip((np.abs(Y)-2.2)/3.0, 0, 1)          # flatten near the track
Z -= 0.02
ground = mesh_from_grid("Ground", X, Y, Z, m_sand); move_to(ground, env)
# density group: no shrubs near the track
vg = ground.vertex_groups.new(name="dens")
for v in ground.data.vertices:
    w = min(max((abs(v.co.y)-2.6)/2.0, 0), 1); vg.add([v.index], w, "REPLACE")

m_rock = mat_strata("CanyonRock")
def cliff(name, y0, y1, side, H, xr=(-170, 60)):
    nx_, ny_ = 330, 70
    xs_ = np.linspace(xr[0], xr[1], nx_); ys_ = np.linspace(y0, y1, ny_)
    X_, Y_ = np.meshgrid(xs_, ys_); Z_ = np.zeros_like(X_)
    for j in range(ny_):
        for i in range(nx_):
            x, y = X_[j, i], Y_[j, i]
            d = (y-y0)/(y1-y0)                           # 0 at canyon floor edge
            n = noise.noise(Vector((x*0.035, y*0.06, 1.7)))
            edge = 0.08 + 0.10*noise.noise(Vector((x*0.02, 5, 0)))
            prof = ease((d-edge)/0.25)                   # steep cliff
            steps = 5.0; s = prof*steps; k = math.floor(s); fr = s-k
            ter = (k + ease(min(fr*2.2, 1)))/steps       # terraces
            rid = 1.0-abs(noise.noise(Vector((x*0.12, y*0.12, 8.0))))
            Z_[j, i] = 1.8*rid*prof + H*ter*(1.0+0.25*n) + 2.4*noise.noise(Vector((x*0.22, y*0.22, 3)))*prof + 0.6*noise.noise(Vector((x*0.9, y*0.9, 4)))*prof + 0.4*n
    if side < 0: Z_ = Z_[::-1]
    o = mesh_from_grid(name, X_, Y_, Z_, m_rock); move_to(o, env)
    for p_ in o.data.polygons: p_.use_smooth = False
    return o
cliff("CliffNorth", 12.0, 38, 1, 28)
cliff("CliffSouth", -36, -12.5, -1, 22)
# boulders at cliff base
m_boulder = mat_varied("Boulder", (0.45, 0.16, 0.07), (0.75, 0.40, 0.18), rough=0.9, scale=2, bump=0.5)
for k in range(70):
    side = random.choice([1, -1]); x = random.uniform(-150, 45)
    y = (random.uniform(11.0, 14.0) if side > 0 else random.uniform(-13.5, -11.5))
    r = random.uniform(0.5, 2.4)
    b = rock_mesh(f"Boulder{k}", r, k+11, env, m_boulder); b.location = (x, y, r*0.2)
    b.rotation_euler = (random.random(), random.random(), random.random()*6)
# distant mesas
for k in range(9):
    x = random.uniform(-330, -210); y = random.uniform(-60, 60); r = random.uniform(15, 40); h = random.uniform(25, 55)
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=r, radius2=r*0.75, depth=h, location=(x, y, h/2-1))
    o = bpy.context.active_object; o.name = f"Mesa{k}"; o.data.materials.append(m_rock); move_to(o, env)
    md = o.modifiers.new("sub", "SUBSURF"); md.levels = 2; md.render_levels = 2
    tx = bpy.data.textures.new(f"mesaT{k}", "CLOUDS"); tx.noise_scale = 6
    md2 = o.modifiers.new("disp", "DISPLACE"); md2.texture = tx; md2.strength = 3
# far ground
bpy.ops.mesh.primitive_plane_add(size=1200, location=(-200, 0, -0.6))
fg = bpy.context.active_object; fg.name = "FarGround"; fg.data.materials.append(m_sand); move_to(fg, env)

# ================================================================ TRACK
trk = new_coll("Track")
m_ball = mat_varied("Ballast", (0.36, 0.31, 0.27), (0.58, 0.52, 0.46), rough=0.9, scale=3, bump=0.6)
m_tie = mat_varied("TieWood", (0.22, 0.12, 0.06), (0.48, 0.30, 0.16), rough=0.85, scale=4, bump=0.8, grain=True)
m_rail = mat_principled("RailSteel", (0.38, 0.33, 0.30), rough=0.38, metal=1.0)
m_railtop = mat_principled("RailTop", (0.80, 0.78, 0.75), rough=0.18, metal=1.0)
m_rust = mat_varied("Rust", (0.25, 0.10, 0.05), (0.45, 0.22, 0.10), rough=0.7, scale=12, bump=0.4, metal=0.4)
# ballast bed (trapezoid extrusion along X)
prof = [(-2.1, 0.0), (-1.45, 0.29), (1.45, 0.29), (2.1, 0.0)]
bm = bmesh.new(); vs = []
for xx in (-175, 60):
    vs.append([bm.verts.new((xx, y, z)) for y, z in prof])
for i in range(3): bm.faces.new((vs[0][i], vs[0][i+1], vs[1][i+1], vs[1][i]))
me = bpy.data.meshes.new("Ballast"); bm.to_mesh(me); bm.free()
bal = bpy.data.objects.new("Ballast", me); link(bal, trk); me.materials.append(m_ball)
# gravel rocks (instanced)
rk = bpy.data.collections.new("RockSrc"); col_main.children.link(rk)
m_grav = mat_varied("Gravel", (0.20, 0.17, 0.15), (0.52, 0.46, 0.40), rough=0.85, scale=8, bump=0.5)
for k in range(6): rock_mesh(f"rk{k}", 1.0, 100+k, rk, m_grav)
def scatter(emitter, coll_src, count, size, rand=0.6, seed=1, vgroup=None, name="ps"):
    md = emitter.modifiers.new(name, "PARTICLE_SYSTEM"); ps = md.particle_system; st = ps.settings
    st.type = "HAIR"; st.use_advanced_hair = True; st.count = count; st.hair_length = 1
    st.render_type = "COLLECTION"; st.instance_collection = coll_src; st.use_collection_pick_random = True
    st.particle_size = size; st.size_random = rand; st.use_rotations = True; st.rotation_mode = "GLOB_Z"
    st.rotation_factor_random = 1.0; st.phase_factor_random = 2.0; st.emit_from = "FACE"; st.use_even_distribution = True
    st.use_rotation_instance = True
    ps.seed = seed
    if vgroup: ps.vertex_group_density = vgroup
    return ps
bpy.ops.mesh.primitive_plane_add(size=1, location=(-12.5, 0, 0.30)); ge = bpy.context.active_object
ge.name = "GravelTop"; ge.scale = (55, 2.9, 1); bpy.ops.object.transform_apply(scale=True); move_to(ge, trk)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.subdivide(number_cuts=40); bpy.ops.object.mode_set(mode="OBJECT")
ge.hide_render = False; ge.data.materials.append(m_ball)
scatter(ge, rk, 50000, 0.046, seed=3, name="gravel")
bpy.ops.mesh.primitive_plane_add(size=1, location=(-100, 0, 0.32)); gf = bpy.context.active_object; gf.name="GravelFar"; gf.scale=(150,2.9,1); bpy.ops.object.transform_apply(scale=True); move_to(gf, trk); gf.data.materials.append(m_ball)
# slopes gravel
for s in (1, -1):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-57.5, s*1.77, 0.15)); gs = bpy.context.active_object
    gs.name = f"GravelSlope{s}"; gs.scale = (235, 0.75, 1); gs.rotation_euler = (s*-0.42, 0, 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True); move_to(gs, trk); gs.data.materials.append(m_ball)
    scatter(gs, rk, 14000, 0.07, seed=5+s, name="gravelS")
# ties
tie_proto = box("Tie", (0.23, 2.6, 0.16), (0, 0, 0), m_tie, bevel=0.012)
tie_proto.data.name = "TieMesh"
xx = -172.0; k = 0
while xx < 58:
    t = tie_proto if k == 0 else bpy.data.objects.new(f"Tie{k}", tie_proto.data)
    if k: link(t, trk)
    else: move_to(t, trk)
    t.location = (xx + random.uniform(-0.03, 0.03), random.uniform(-0.04, 0.04), 0.285)
    t.rotation_euler = (random.uniform(-0.02, 0.02), random.uniform(-0.02, 0.02), random.uniform(-0.035, 0.035))
    xx += 0.6; k += 1
# rails (profile: foot, web, head)
def rail(y):
    parts = [box("RailFoot", (232, 0.13, 0.025), (-57, y, 0.377), m_rail),
             box("RailWeb", (232, 0.03, 0.11), (-57, y, 0.445), m_rust),
             box("RailHead", (232, 0.07, 0.045), (-57, y, 0.52), m_rail, bevel=0.008),
             box("RailShine", (232, 0.05, 0.004), (-57, y, 0.5435), m_railtop)]
    for p in parts: move_to(p, trk)
rail(0.7175); rail(-0.7175)
# tie plates + spikes near the action
m_plate = mat_varied("Plate", (0.15, 0.12, 0.11), (0.32, 0.22, 0.16), rough=0.6, scale=15, metal=0.6)
for k in range(-30, 18):
    x = round(k*0.6, 3)
    for y in (0.7175, -0.7175):
        p = box("Plate", (0.18, 0.34, 0.012), (x, y, 0.371), m_plate); move_to(p, trk)
        for dy in (-0.11, 0.11):
            sp = cyl("SpikeHd", 0.016, 0.02, (x+random.uniform(-0.04, 0.04), y+dy, 0.385), m_rust, verts=8); move_to(sp, trk)

# ================================================================ SET DRESSING
prop = new_coll("Props")
m_metal_dark = mat_principled("DarkMetal", (0.08, 0.08, 0.09), rough=0.45, metal=1.0)
m_green = mat_varied("ToolboxGreen", (0.05, 0.32, 0.18), (0.10, 0.45, 0.25), rough=0.5, scale=10, bump=0.1, metal=0.3)
m_crate = mat_varied("CrateWood", (0.45, 0.28, 0.14), (0.70, 0.48, 0.26), rough=0.8, scale=5, bump=0.5, grain=True)
m_barrel = mat_varied("BarrelWood", (0.35, 0.18, 0.08), (0.55, 0.33, 0.16), rough=0.7, scale=5, grain=True)
m_white = mat_principled("PaintWhite", (0.85, 0.84, 0.80), rough=0.6)
m_redp = mat_principled("PaintRed", (0.65, 0.06, 0.04), rough=0.5)
m_blue = mat_principled("FlagBlue", (0.03, 0.12, 0.65), rough=0.7)
m_glass = mat_principled("LanternGlass", (1.0, 0.75, 0.35), rough=0.1)
m_glass.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.6, 0.2, 1)
m_glass.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.0
def grp(objs, name, loc, rotz=0.0):
    e = bpy.data.objects.new(name, None); link(e, prop); e.location = loc; e.rotation_euler = (0, 0, rotz)
    for o in objs: move_to(o, prop); o.parent = e
    return e
# toolbox
tb = [box("TbBody", (0.62, 0.30, 0.24), (0, 0, 0.12), m_green, bevel=0.015),
      box("TbLid", (0.64, 0.32, 0.05), (0, 0, 0.265), m_green, bevel=0.012),
      box("TbHandle", (0.28, 0.03, 0.03), (0, 0, 0.33), m_metal_dark),
      box("TbLatch", (0.05, 0.02, 0.06), (0, -0.16, 0.22), m_metal_dark)]
grp(tb, "Toolbox", (-1.3, 2.35, 0.0), 0.25)
# spike crate with spikes
cr = [box("CrBase", (0.6, 0.45, 0.34), (0, 0, 0.17), m_crate, bevel=0.01)]
for i in range(4): cr.append(box(f"CrSlat{i}", (0.62, 0.47, 0.05), (0, 0, 0.04+i*0.09), m_crate, bevel=0.006))
for i in range(22):
    cr.append(cyl(f"CrSpike{i}", 0.012, 0.18, (random.uniform(-0.25, 0.25), random.uniform(-0.18, 0.18), 0.36),
                  m_rust, rot=(random.uniform(-0.4, 0.4), random.uniform(-0.4, 0.4), 0), verts=6))
cr.append(cyl("Lantern", 0.06, 0.14, (0.18, 0.05, 0.44), m_glass, verts=12))
cr.append(cyl("LanternTop", 0.07, 0.03, (0.18, 0.05, 0.525), m_metal_dark, verts=12))
grp(cr, "SpikeCrate", (1.05, 2.55, 0.0), -0.2)
lant = bpy.data.lights.new("LanternLight", "POINT"); lant.energy = 6; lant.color = (1, 0.6, 0.25); lant.shadow_soft_size = 0.05
lo = bpy.data.objects.new("LanternLight", lant); link(lo, prop); lo.location = (1.22, 2.55, 0.44)
# water barrel
bl = [cyl("Barrel", 0.3, 0.8, (0, 0, 0.4), m_barrel, verts=32)]
for zb in (0.12, 0.4, 0.68): bl.append(cyl("Band", 0.307, 0.035, (0, 0, zb), m_metal_dark, verts=32))
grp(bl, "Barrel", (-2.5, 3.1, 0.0))
# flag pole + waving flag
fp = cyl("FlagPole", 0.025, 2.6, (-0.2, 3.3, 1.3), m_white, verts=12); move_to(fp, prop)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=30, y_subdivisions=16, size=1, location=(0.22, 3.3, 2.32), rotation=(math.pi/2, 0, 0))
fl = bpy.context.active_object; fl.name = "Flag"; fl.scale = (0.8, 0.5, 1); fl.data.materials.append(m_blue); move_to(fl, prop)
wv = fl.modifiers.new("wave", "WAVE"); wv.use_normal = True; wv.use_x = False; wv.use_y = False
wv.height = 0.05; wv.width = 0.35; wv.speed = 0.12; wv.start_position_x = -0.42; wv.falloff_radius = 0
sol = fl.modifiers.new("sol", "SOLIDIFY"); sol.thickness = 0.01
# mile sign
ms = [cyl("SignPost", 0.04, 1.3, (0, 0, 0.65), m_crate, verts=10), box("SignBoard", (0.5, 0.04, 0.32), (0, -0.03, 1.15), m_white, bevel=0.01)]
grp(ms, "MileSign", (2.2, 2.25, 0.0), -0.35)
bpy.ops.object.text_add(location=(2.2-0.13, 2.25-0.06, 1.07)); tx = bpy.context.active_object
tx.data.body = "39"; tx.data.size = 0.22; tx.data.extrude = 0.004; tx.rotation_euler = (math.pi/2, 0, -0.35)
tx.location = (2.06, 2.17, 1.07); tx.data.materials.append(m_redp); move_to(tx, prop)
# handcar further up the track (depth layer for the wide shot)
m_hc = mat_varied("HandcarRed", (0.55, 0.06, 0.03), (0.75, 0.12, 0.05), rough=0.5, scale=6, bump=0.15)
hc = [box("HcDeck", (1.7, 1.5, 0.09), (0, 0, 0.82), m_crate, bevel=0.01), box("HcFrame", (1.8, 1.3, 0.16), (0, 0, 0.7), m_hc, bevel=0.02),
      box("HcPost", (0.12, 0.12, 0.9), (0, 0, 1.3), m_hc), box("HcBeam", (1.6, 0.08, 0.08), (0, 0, 1.78), m_metal_dark, rot=(0, 0.25, 0))]
for xw in (-0.55, 0.55):
    for yw in (-0.7175, 0.7175):
        hc.append(cyl("HcWheel", 0.23, 0.07, (xw, yw, 0.78), m_metal_dark, rot=(math.pi/2, 0, 0), verts=24))
grp(hc, "Handcar", (-9.5, 0, -0.2))
# telegraph poles + sagging wires
m_pole = mat_varied("PoleWood", (0.22, 0.14, 0.08), (0.38, 0.26, 0.16), rough=0.9, scale=3, grain=True)
m_ins = mat_principled("Insulator", (0.15, 0.55, 0.40), rough=0.05)
m_wire = mat_principled("Wire", (0.02, 0.02, 0.02), rough=0.5)
pole_tops = []
for k, px in enumerate(np.arange(-160, 50, 14.0)):
    px = float(px) + random.uniform(-0.6, 0.6); py = -3.6
    p = cyl(f"Pole{k}", 0.11, 7.2, (px, py, 3.6), m_pole, verts=12, rot=(random.uniform(-0.02, 0.02), random.uniform(-0.02, 0.02), 0)); move_to(p, prop)
    b_ = box(f"Cross{k}", (0.12, 1.5, 0.12), (px, py, 6.7), m_pole); move_to(b_, prop)
    for dy in (-0.6, 0.6):
        i_ = cyl(f"Ins{k}", 0.04, 0.1, (px, py+dy, 6.82), m_ins, verts=10); move_to(i_, prop)
    pole_tops.append((px, py))
for a_, b_ in zip(pole_tops[:-1], pole_tops[1:]):
    for dy in (-0.6, 0.6):
        cu = bpy.data.curves.new("wire", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.007
        sp = cu.splines.new("POLY"); sp.points.add(15)
        for i in range(16):
            t = i/15; x = lerp(a_[0], b_[0], t); sag = 0.55*4*t*(1-t)
            sp.points[i].co = (x, a_[1]+dy, 6.86-sag, 1)
        w = bpy.data.objects.new("Wire", cu); link(w, prop); cu.materials.append(m_wire)
# cacti
m_cact = mat_varied("Cactus", (0.10, 0.28, 0.10), (0.25, 0.45, 0.18), rough=0.7, scale=8, bump=0.6)
def cactus(loc, h):
    parts = [cyl("CaT", 0.16, h, (0, 0, h/2), m_cact, verts=12), sphere("CaTop", 0.16, (0, 0, h), m_cact, sub=2)]
    for s in (1, -1):
        if random.random() < 0.8:
            zh = h*random.uniform(0.35, 0.6); ah = h*random.uniform(0.25, 0.4)
            parts.append(cyl("CaArmH", 0.1, 0.35, (s*0.25, 0, zh), m_cact, rot=(0, math.pi/2, 0), verts=10))
            parts.append(cyl("CaArmV", 0.1, ah, (s*0.42, 0, zh+ah/2), m_cact, verts=10))
            parts.append(sphere("CaArmT", 0.1, (s*0.42, 0, zh+ah), m_cact, sub=2))
    for o in parts:
        md = o.modifiers.new("dsp", "DISPLACE"); md.strength = 0.0
    grp(parts, "Cactus", loc, random.uniform(0, 6))
for k in range(34):
    y = random.choice([random.uniform(3.5, 11.5), random.uniform(-11.5, -4.4)]); x = random.uniform(-110, 30)
    if abs(x) < 4 and y > 0: continue
    cactus((x, y, 0), random.uniform(1.2, 3.2))
cactus((-3.6, 4.4, 0), 2.6); cactus((3.2, 5.2, 0), 2.1)
# shrubs (instanced)
sh = bpy.data.collections.new("ShrubSrc"); col_main.children.link(sh)
m_shrub = mat_varied("Shrub", (0.25, 0.28, 0.10), (0.52, 0.50, 0.22), rough=0.9, scale=6, bump=0.8)
for k in range(4):
    objs = []
    for i in range(7):
        objs.append(sphere("sb", random.uniform(0.25, 0.45), (random.uniform(-0.4, 0.4), random.uniform(-0.4, 0.4), random.uniform(0.1, 0.4)), m_shrub, sub=2))
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.active_object; o.name = f"Shrub{k}"
    tx = bpy.data.textures.new("shrubT", "CLOUDS"); tx.noise_scale = 0.15
    md = o.modifiers.new("d", "DISPLACE"); md.texture = tx; md.strength = 0.12
    move_to(o, sh); o.location = (0, 0, 0)
    bpy.ops.object.select_all(action="DESELECT")
scatter(ground, sh, 1400, 0.9, rand=0.7, seed=9, vgroup="dens", name="shrubs")
scatter(ground, rk, 4000, 0.1, rand=0.8, seed=12, vgroup="dens", name="pebbles")
# tumbleweed (rolls across the wide shot)
m_tw = mat_principled("Tumbleweed", (0.45, 0.30, 0.15), rough=0.9)
bpy.ops.mesh.primitive_ico_sphere_add(radius=0.45, subdivisions=2, location=(0, 0, 0)); tw = bpy.context.active_object; tw.name = "Tumbleweed"
wm = tw.modifiers.new("wire", "WIREFRAME"); wm.thickness = 0.018; tw.data.materials.append(m_tw); move_to(tw, prop)
bpy.ops.mesh.primitive_ico_sphere_add(radius=0.4, subdivisions=2, location=(0, 0, 0), rotation=(0.6, 0.4, 0.2)); tw2 = bpy.context.active_object
wm = tw2.modifiers.new("wire", "WIREFRAME"); wm.thickness = 0.014; tw2.data.materials.append(m_tw); move_to(tw2, prop); tw2.parent = tw
# clouds
m_cloud = mat_principled("Cloud", (1.0, 0.96, 0.92), rough=1.0)
m_cloud.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 0.85, 0.75, 1)
m_cloud.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.25
cl = new_coll("Clouds")
for k in range(14):
    if k < 8: cx, cy = random.uniform(-260, -120), random.uniform(-90, 90)
    else: cx, cy = random.uniform(-120, 40), random.uniform(60, 140)
    cz = random.uniform(55, 95); objs = []
    for i in range(9):
        r = random.uniform(5, 11)
        objs.append(sphere("cl", r, (cx+random.uniform(-14, 14), cy+random.uniform(-6, 6), cz+random.uniform(-2, 4)), m_cloud, sub=3, scale=(1.3, 1, 0.75)))
    for o in objs: move_to(o, cl)
# water tower far back
m_tank = mat_varied("TankWood", (0.30, 0.18, 0.10), (0.50, 0.33, 0.18), rough=0.8, scale=3, grain=True)
wt = [cyl("Tank", 2.2, 3.0, (0, 0, 7.5), m_tank, verts=32)]
bpy.ops.mesh.primitive_cone_add(radius1=2.5, depth=1.4, location=(0, 0, 9.7), vertices=32); wt.append(bpy.context.active_object); wt[-1].data.materials.append(m_metal_dark)
for a in range(4):
    ang = a*math.pi/2+0.78
    wt.append(cyl("Leg", 0.14, 6.2, (1.6*math.cos(ang), 1.6*math.sin(ang), 3.1), m_pole, verts=8))
grp(wt, "WaterTower", (-42, 5.8, 0))
for k in (0, 1): sc.collection.children[k].hide_render = False
bpy.context.view_layer.layer_collection.children["RockSrc"].exclude = True
bpy.context.view_layer.layer_collection.children["ShrubSrc"].exclude = True

# ================================================================ 2D CHARACTER TEXTURES (numpy SDF)
RES = 512
yy, xx_ = np.mgrid[0:RES, 0:RES]
U = (xx_+0.5)/RES*2-1; V = 1-(yy+0.5)/RES*2   # [-1,1], V up
PIX = 2.0/RES
def cov(d): return np.clip(0.5 - d/(PIX*1.2), 0, 1)
def sd_ellipse(cx, cy, rx, ry): return (np.sqrt(((U-cx)/rx)**2+((V-cy)/ry)**2)-1)*min(rx, ry)
def sd_seg(ax, ay, bx, by, r):
    pax, pay = U-ax, V-ay; bax, bay = bx-ax, by-ay
    h = np.clip((pax*bax+pay*bay)/(bax*bax+bay*bay+1e-9), 0, 1)
    return np.sqrt((pax-bax*h)**2+(pay-bay*h)**2)-r
def sd_poly(pts, r):
    d = np.full(U.shape, 9.0)
    for a, b in zip(pts[:-1], pts[1:]): d = np.minimum(d, sd_seg(a[0], a[1], b[0], b[1], r))
    return d
def sd_rrect(cx, cy, hw, hh, rr):
    qx = np.abs(U-cx)-hw+rr; qy = np.abs(V-cy)-hh+rr
    return np.sqrt(np.maximum(qx, 0)**2+np.maximum(qy, 0)**2)+np.minimum(np.maximum(qx, qy), 0)-rr
def arc_pts(cx, cy, w, curve, n=24, a0=-1, a1=1):
    return [(cx+w*t, cy+curve*(t*t-1)*-1*-1 if False else cy - curve*(1-t*t)) for t in np.linspace(a0, a1, n)]
class Canvas:
    def __init__(s): s.c = np.zeros((RES, RES, 4), np.float32)
    def fill(s, d, col):
        a = cov(d)[..., None]; c = np.array([*col, 1.0], np.float32)
        s.c = s.c*(1-a) + c*a
    def outline_fill(s, d, col, w=0.035):
        s.fill(d-w, (0.02, 0.02, 0.02)); s.fill(d, col)
def save(cv, name):
    img = bpy.data.images.new(name, RES, RES, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(cv.c[::-1], dtype=np.float32).ravel()); img.filepath_raw = os.path.join(TEX, name+".png")
    img.file_format = "PNG"; img.save(); return img
BLACK = (0.015, 0.015, 0.015)
# head (white, bold outline, brown side hair)
cv = Canvas(); d_head = sd_ellipse(0, -0.02, 0.86, 0.86)
cv.fill(d_head-0.06, BLACK); cv.fill(d_head, (0.98, 0.97, 0.95))
hair = np.maximum(d_head, -np.minimum(sd_ellipse(0, -0.35, 0.73, 0.75), 9))
hair = np.maximum(hair, 0.42-V)
cv.fill(hair, (0.36, 0.20, 0.10))
cv.fill(np.abs(sd_ellipse(0, -0.35, 0.73, 0.75))-0.012+np.maximum(0, 0.42-V)*9 + np.maximum(0, d_head+0.02)*9, BLACK)
img_head = save(cv, "head")
# engineer cap: striped dome + brim
cv = Canvas()
dome = np.maximum(sd_ellipse(0, -0.25, 0.86, 0.95), -(V+0.25))
cv.fill(dome-0.06, BLACK)
stripes = (np.floor((U+1)*7) % 2)
cvd = cov(dome)[..., None]
col_st = np.where(stripes[..., None] > 0, np.array([0.93, 0.94, 0.98, 1], np.float32), np.array([0.10, 0.20, 0.55, 1], np.float32))
cv.c = cv.c*(1-cvd) + col_st*cvd
for xs_ in np.linspace(-0.85, 0.85, 14): pass
brim = sd_rrect(0.18, -0.30, 0.92, 0.09, 0.08)
cv.fill(brim-0.05, BLACK); cv.fill(brim, (0.08, 0.14, 0.40))
img_cap = save(cv, "cap")
# torso: white shirt, green vest, red bandana, buttons
cv = Canvas()
torso = sd_rrect(0, -0.05, 0.62, 0.88, 0.55)
cv.fill(torso-0.07, BLACK); cv.fill(torso, (0.95, 0.94, 0.90))
vestL = np.maximum(torso, U+0.12); vestR = np.maximum(torso, -U+0.12)
cv.fill(vestL, (0.05, 0.50, 0.42)); cv.fill(vestR, (0.05, 0.50, 0.42))
cv.fill(np.abs(U+0.12)-0.02+np.maximum(torso, 0)*9, BLACK); cv.fill(np.abs(U-0.12)-0.02+np.maximum(torso, 0)*9, BLACK)
belt = np.maximum(torso, np.abs(V+0.78)-0.08); cv.fill(belt, (0.30, 0.17, 0.08))
cv.fill(sd_rrect(0, -0.78, 0.09, 0.07, 0.02)-0.0, (0.85, 0.70, 0.20))
band = sd_poly([(-0.42, 0.76), (0.0, 0.42), (0.42, 0.76)], 0.10)
cv.fill(band-0.04, BLACK); cv.fill(band, (0.80, 0.08, 0.06))
cv.fill(sd_ellipse(0.03, 0.50, 0.07, 0.06), (0.95, 0.95, 0.95))
for vy in (0.15, -0.15, -0.45):
    cv.fill(sd_ellipse(-0.25, vy, 0.045, 0.045), (0.85, 0.70, 0.20)); cv.fill(sd_ellipse(0.25, vy, 0.045, 0.045), (0.85, 0.70, 0.20))
pk = sd_rrect(0.38, 0.12, 0.13, 0.09, 0.02); cv.fill(pk-0.025, BLACK); cv.fill(pk, (0.04, 0.42, 0.35))
img_body = save(cv, "body")

# face sequence -------------------------------------------------------------
def face_state(f):
    s = dict(eye="open", brow=0.0, browy=0.0, mouth="smirk", mw=0.18, sweat=0.0, look=(0, 0), squint=0.0)
    if f <= 45:
        s["mouth"] = "whistle"; s["look"] = (0.03*math.sin(f*0.15), 0)
        if 24 <= f <= 27: s["eye"] = "blink"
    elif f <= 75:
        s["mouth"] = "smirk"; s["brow"] = 0.25*ease((f-50)/12); s["look"] = (0.08*ease((f-46)/10), 0)
        if 58 <= f <= 61: s["eye"] = "blink"
    elif f < 92:
        s["mouth"] = "grit"; s["brow"] = 0.45; s["browy"] = -0.04; s["squint"] = 0.4
    elif f < 100:
        s["eye"] = "squeeze"; s["mouth"] = "grit"; s["brow"] = 0.5; s["browy"] = -0.05
    elif f < 133:
        s["eye"] = "happy"; s["mouth"] = "grin"; s["brow"] = -0.25; s["browy"] = 0.06
        if f >= 122: s["mw"] = 0.24
    else:
        s["eye"] = "wide"; s["mouth"] = "oh"; s["brow"] = -0.45; s["browy"] = 0.14 + 0.03*ease((f-133)/4)
        s["sweat"] = ease((f-137)/6); s["look"] = (0.12*ease((f-134)/5), 0.08*ease((f-136)/8))
    return s
def draw_face(s, path):
    cv = Canvas(); ex = 0.30; ey = 0.08; lx, ly = s["look"]
    for side in (-1, 1):
        cx = side*ex + lx
        e = s["eye"]
        if e == "open":
            ry = 0.13*(1-s["squint"]*0.5); cv.fill(sd_ellipse(cx, ey+ly, 0.085, ry), BLACK)
            cv.fill(sd_ellipse(cx+0.025, ey+ly+0.045, 0.022, 0.022), (1, 1, 1))
        elif e == "blink": cv.fill(sd_poly([(cx-0.09, ey), (cx+0.09, ey)], 0.022), BLACK)
        elif e == "happy": cv.fill(sd_poly([(cx-0.11, ey-0.03), (cx, ey+0.07), (cx+0.11, ey-0.03)], 0.026), BLACK)
        elif e == "squeeze": cv.fill(sd_poly([(cx-side*0.10, ey+0.07), (cx+side*0.06, ey), (cx-side*0.10, ey-0.07)], 0.026), BLACK)
        elif e == "wide":
            cv.fill(sd_ellipse(cx, ey+0.02, 0.16, 0.17)-0.03, BLACK); cv.fill(sd_ellipse(cx, ey+0.02, 0.16, 0.17), (1, 1, 1))
            cv.fill(sd_ellipse(cx+lx*0.6, ey+0.02+ly*0.5, 0.045, 0.05), BLACK)
        # brows
        by = ey + 0.24 + s["browy"] + (0.06 if e == "wide" else 0); tilt = s["brow"]*side
        cv.fill(sd_poly([(cx-0.12, by + tilt*0.10*-1), (cx+0.12, by + tilt*0.10)], 0.03) if side > 0 else
                sd_poly([(cx-0.12, by - tilt*0.10), (cx+0.12, by + tilt*0.10*-1*-1)], 0.03), BLACK)
    my = -0.36; m = s["mouth"]; w = s["mw"]
    if m == "smirk": cv.fill(sd_poly(arc_pts(0.04, my, w, -0.05)[6:], 0.026), BLACK)
    elif m == "whistle":
        cv.fill(sd_ellipse(0.0, my+0.01, 0.06, 0.07)-0.025, BLACK); cv.fill(sd_ellipse(0.0, my+0.01, 0.06, 0.07), (0.55, 0.12, 0.12))
    elif m == "grit":
        d = sd_rrect(0, my, 0.22, 0.07, 0.04); cv.fill(d-0.025, BLACK); cv.fill(d, (1, 1, 1))
        cv.fill(np.maximum(np.abs(V-my)-0.008, sd_rrect(0, my, 0.22, 0.07, 0.04)), BLACK)
        for tx_ in (-0.11, 0, 0.11): cv.fill(np.maximum(np.abs(U-tx_)-0.008, d), BLACK)
    elif m == "grin":
        d = np.maximum(sd_ellipse(0, my+0.06, w+0.06, 0.20), V-(my+0.04))
        cv.fill(d-0.025, BLACK); cv.fill(d, (0.45, 0.06, 0.08))
        cv.fill(np.maximum(d, (my-0.02)-V), (1, 1, 1))
        cv.fill(np.maximum(sd_ellipse(0, my-0.15, 0.12, 0.06), d), (0.85, 0.35, 0.40))
    elif m == "oh":
        cv.fill(sd_ellipse(0.02, my-0.02, 0.07, 0.09)-0.025, BLACK); cv.fill(sd_ellipse(0.02, my-0.02, 0.07, 0.09), (0.45, 0.06, 0.08))
    if s["sweat"] > 0.01:
        k = s["sweat"]; sx, sy = 0.66, 0.12 - 0.12*k
        dr = np.minimum(sd_ellipse(sx, sy, 0.07, 0.08), sd_poly([(sx, sy+0.2), (sx, sy+0.02)], 0.01)+np.maximum(0, -(V-sy))*0)
        d2 = np.maximum(sd_ellipse(sx, sy+0.05, 0.075, 0.14), -(sy-0.08-V)*-1*0 - 0)
        cv.fill(d2-0.02, BLACK); cv.fill(d2, (0.45, 0.80, 1.0)); cv.fill(sd_ellipse(sx-0.02, sy+0.03, 0.018, 0.03), (1, 1, 1))
    img = bpy.data.images.new("facetmp", RES, RES, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(cv.c[::-1], dtype=np.float32).ravel()); img.filepath_raw = path; img.file_format = "PNG"; img.save()
    bpy.data.images.remove(img)
cache = {}
for f in range(1, NF+1):
    key = repr(face_state(f)); p = os.path.join(TEX, f"face_{f:04d}.png")
    draw_face(face_state(f), p)
img_face = bpy.data.images.load(os.path.join(TEX, "face_0001.png")); img_face.source = "SEQUENCE"

# ================================================================ CHARACTER RIG (2D parts in 3D)
ch = new_coll("Character")
def card(name, img, w, h, mat_name):
    bpy.ops.mesh.primitive_plane_add(size=1, rotation=(math.pi/2, 0, 0))
    o = bpy.context.active_object; o.name = name; o.scale = (w, h, 1)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    m = mat_flat(mat_name, img); o.data.materials.append(m); move_to(o, ch)
    o.visible_shadow = True
    return o, m
root = bpy.data.objects.new("CharRoot", None); link(root, ch)
body, _ = card("Body", img_body, 0.42, 0.56, "M_Body")
head, _ = card("Head", img_head, 0.62, 0.62, "M_Head")
face, m_face = card("Face", img_face, 0.62, 0.62, "M_Face")
tn = m_face.node_tree.nodes[m_face["tex_node"]]
tn.image_user.frame_duration = NF; tn.image_user.frame_start = 1; tn.image_user.frame_offset = 0; tn.image_user.use_auto_refresh = True
cap, _ = card("Cap", img_cap, 0.56, 0.36, "M_Cap")
for o in (body, head, face, cap): o.parent = root
face.parent = head; cap.parent = head
m_ink = mat_flat("Ink", None, BLACK)
def limb(name):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.017; cu.bevel_resolution = 3
    cu.resolution_u = 16; sp = cu.splines.new("NURBS"); sp.points.add(2); sp.order_u = 3; sp.use_endpoint_u = True
    o = bpy.data.objects.new(name, cu); link(o, ch); cu.materials.append(m_ink); o.parent = root; return o
armR, armL, legR, legL = limb("ArmR"), limb("ArmL"), limb("LegR"), limb("LegL")
handR = sphere("HandR", 0.034, (0, 0, 0), m_ink, sub=2, coll=ch); handL = sphere("HandL", 0.034, (0, 0, 0), m_ink, sub=2, coll=ch)
footR = sphere("FootR", 0.05, (0, 0, 0), m_ink, sub=2, scale=(1.5, 0.9, 0.7), coll=ch); footL = sphere("FootL", 0.05, (0, 0, 0), m_ink, sub=2, scale=(1.5, 0.9, 0.7), coll=ch)
for o in (handR, handL, footR, footL): o.parent = root
# 3D sledgehammer prop
m_handle = mat_varied("HammerHandle", (0.55, 0.36, 0.18), (0.75, 0.55, 0.30), rough=0.6, scale=6, grain=True)
m_steel = mat_principled("HammerSteel", (0.30, 0.30, 0.32), rough=0.3, metal=1.0)
hammer = bpy.data.objects.new("Hammer", None); link(hammer, ch); hammer.parent = root
HL = 0.85
hh_ = cyl("Handle", 0.022, HL, (HL/2, 0, 0), m_handle, rot=(0, math.pi/2, 0), verts=12, coll=ch); hh_.parent = hammer
hd = cyl("HammerHead", 0.06, 0.24, (HL, 0, 0), m_steel, verts=16, coll=ch); hd.parent = hammer
hd.modifiers.new("bev", "BEVEL").width = 0.01
# spike that gets hit
spike = bpy.data.objects.new("LooseSpike", None); link(spike, ch)
s1 = cyl("SpikeShaft", 0.02, 0.26, (0, 0, -0.13), m_rust, verts=8, coll=ch); s1.parent = spike
s2 = box("SpikeHead", (0.08, 0.045, 0.022), (0.01, 0, 0.0), m_rust, coll=ch); s2.parent = spike
# impact FX
m_dust = mat_principled("Dust", (0.85, 0.70, 0.50), rough=1.0); m_dust.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.55
dust = [sphere(f"Dust{i}", 1.0, (0, 0, -50), m_dust, sub=2, coll=ch) for i in range(16)]
m_spark = mat_principled("Spark", (1, 0.6, 0.2), rough=0.5)
m_spark.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 0.55, 0.15, 1)
m_spark.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 25
sparks = [sphere(f"Spark{i}", 0.008, (0, 0, -50), m_spark, sub=1, scale=(4, 1, 1), coll=ch) for i in range(14)]

# ================================================================ ANIMATION (all procedural, keyed every frame)
ROOT_Y, ROOT_Z = -1.05, 0.30
TH1 = math.radians(90); TH2 = math.radians(30)
def Rz(th): return Matrix.Rotation(th, 4, "Z")
def walk_x(f):
    # brisk walk toward camera, decelerating to a stop at f56
    v0 = 0.058  # m/frame
    if f <= 44: return -2.95 + v0*(f-1)
    t = min((f-44)/12, 1); return -2.95 + v0*43 + v0*12*(t - t*t*0.5)
X_STOP = walk_x(56)
# hammer key poses (grip g in card plane, angle a of handle) ----------------
STRIKE_LOCAL = (0.50, 0.17)      # where hammer face meets spike (card-local x,z)
def grip_for_impact(a):
    d = (math.cos(a), math.sin(a)); n = (d[1], -d[0])
    E = (STRIKE_LOCAL[0]-0.12*n[0], STRIKE_LOCAL[1]-0.12*n[1])
    return (E[0]-HL*d[0], E[1]-HL*d[1])
A_IMP = math.radians(-35); G_IMP = grip_for_impact(A_IMP)
P_SH = ((0.30, 0.80), math.radians(68)); P_UP = ((0.36, 1.32), math.radians(118))
P_IMP = (G_IMP, A_IMP); P_REC = ((G_IMP[0]+0.02, G_IMP[1]+0.07), A_IMP+math.radians(9))
P_HOLD = ((G_IMP[0]+0.01, G_IMP[1]+0.03), A_IMP+math.radians(3))
P_LEAN = ((-0.30, 0.90), math.radians(-102))
def hammer_pose(f):
    if f <= 58: return P_SH
    if f <= 80:
        t = (f-58)/22; t = ease(t)
        g = lerp2(P_SH[0], P_UP[0], t); a = lerp(P_SH[1], P_UP[1], t); return (g, a)
    if f <= 92:
        t = ease_in((f-80)/12); return (lerp2(P_UP[0], P_IMP[0], t), lerp(P_UP[1], P_IMP[1], t))
    if f <= 96:
        t = ease_out((f-92)/4); return (lerp2(P_IMP[0], P_REC[0], t), lerp(P_IMP[1], P_REC[1], t))
    if f <= 105:
        t = ease((f-96)/9); return (lerp2(P_REC[0], P_HOLD[0], t), lerp(P_REC[1], P_HOLD[1], t))
    return P_LEAN
def head_point(g, a):
    d = (math.cos(a), math.sin(a)); n = (d[1], -d[0])
    E = (g[0]+HL*d[0], g[1]+HL*d[1]); return (E[0]+0.12*n[0], E[1]+0.12*n[1])

def spring(f, f0, amp, freq=0.55, damp=0.18):
    if f < f0: return 0.0
    t = f-f0; return amp*math.exp(-damp*t)*math.cos(freq*t)

def key(o, path, val, f):
    setattr(o, path, val); o.keyframe_insert(path, frame=f)

def nurbs_set(o, pts, f):
    sp = o.data.splines[0]
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1); sp.points[i].keyframe_insert("co", frame=f)

def bend(a, b, amt):
    mx, mz = (a[0]+b[0])/2, (a[1]+b[1])/2; dx, dz = b[0]-a[0], b[1]-a[1]; L_ = math.hypot(dx, dz)+1e-6
    return (mx - dz/L_*amt, mz + dx/L_*amt)

spike_world = None
for f in range(1, NF+1):
    th = TH1 if f <= 45 else TH2
    x = walk_x(f)
    key(root, "location", Vector((x, ROOT_Y, ROOT_Z)), f)
    key(root, "rotation_euler", Euler((0, 0, th)), f)
    # walk cycle amplitude (fades out at stop)
    wamp = 1.0 if f <= 44 else max(0.0, 1-(f-44)/12)
    ph = (f-1)*2*math.pi/14.0   # step every 7 frames
    bob = 0.035*abs(math.sin(ph))*wamp
    crouch = 0.0
    if 80 <= f <= 92: crouch = 0.03*ease((f-80)/12)
    if f > 92: crouch = 0.07*math.exp(-(f-92)/6) + (0.03 if f < 106 else 0)
    if f < 80 and f > 58: crouch = -0.03*math.sin(math.pi*(f-58)/22)   # rise on wind-up
    pel_z = 0.55 + bob - crouch
    lean = 0.0
    if f <= 44: lean = 0.04*math.sin(ph*0.5)*wamp
    if 58 < f <= 80: lean = -math.radians(6)*ease((f-58)/22)
    if 80 < f <= 96: lean = lerp(-math.radians(6), math.radians(10), ease((f-80)/12))
    if 96 < f <= 105: lean = lerp(math.radians(10), math.radians(3), ease((f-96)/9))
    if f > 105: lean = -math.radians(4) + 0.015*math.sin(f*0.2)
    if f >= 134: lean = -math.radians(4) + math.radians(11)*ease((f-134)/5) + spring(f, 139, math.radians(2))
    # squash/stretch on body
    sq = 1.0 + (0.10*math.exp(-(f-92)/3) if f >= 92 else 0) - (0.04*ease((f-80)/12) if 80 <= f < 92 else 0)
    bx = 0.0
    key(body, "location", Vector((bx, 0.012, pel_z+0.19)), f)
    key(body, "rotation_euler", Euler((0, -lean, 0)), f)
    key(body, "scale", Vector((sq, 1, 1/sq)), f)
    # head on neck with lag spring
    hz_off = spring(f, 92, -0.05, 0.6, 0.22) + 0.01*math.sin(ph)*wamp
    neck = (bx + math.sin(lean)*0.45, pel_z + 0.40)
    htilt = -lean*1.3 + (math.radians(-5)*ease((f-110)/10) if 106 <= f < 134 else 0) + spring(f, 92, math.radians(6), 0.5, 0.2)
    if f >= 134: htilt = -lean*1.2 + spring(f, 134, math.radians(-8), 0.7, 0.2)
    key(head, "location", Vector((neck[0], 0.0, neck[1]+0.28+hz_off)), f)
    key(head, "rotation_euler", Euler((0, htilt, 0)), f)
    key(face, "location", Vector((0, -0.006, 0)), f)
    # cap hops on impact and on the final scare
    cz = 0.255 + max(0, spring(f, 92, 0.11, 0.45, 0.20)) + max(0, spring(f, 134, 0.09, 0.5, 0.25))
    crot = spring(f, 92, math.radians(12), 0.4, 0.15) + spring(f, 134, math.radians(-10), 0.5, 0.2)
    key(cap, "location", Vector((0.03, -0.012, cz)), f)
    key(cap, "rotation_euler", Euler((0, crot, 0)), f)
    # shoulders / hips in card space
    sh_y = pel_z + 0.34
    shR = (0.16 + math.sin(lean)*0.34, sh_y); shL = (-0.16 + math.sin(lean)*0.34, sh_y)
    hipR = (0.08, pel_z); hipL = (-0.08, pel_z)
    # hammer
    g, a = hammer_pose(f)
    hdepth = 0.035 if f <= 84 else -0.07
    if 58 < f <= 84: hdepth = 0.05
    if f > 105: hdepth = -0.04
    key(hammer, "location", Vector((g[0], hdepth, g[1])), f)
    key(hammer, "rotation_euler", Euler((0, -a, 0)), f)
    dvec = (math.cos(a), math.sin(a))
    # hands
    if f <= 58:
        hR = g; hL = (-0.24 - 0.05*math.sin(ph)*wamp, pel_z + 0.05 + 0.04*math.cos(ph)*wamp)
    elif f <= 105:
        hR = g; hL = (g[0]+0.16*dvec[0], g[1]+0.16*dvec[1])
        if f <= 64:   # left hand comes to the handle
            t = ease((f-58)/6); hL = lerp2((-0.24, pel_z+0.05), hL, t)
    else:
        hL = g
        if f < 122: hR = (0.29, pel_z+0.08)                        # fist on hip
        elif f < 132: hR = lerp2((0.29, pel_z+0.08), (0.33, pel_z+0.52), ease((f-122)/7))  # thumbs up
        else: hR = lerp2((0.33, pel_z+0.52), (0.46, pel_z+0.80), ease((f-133)/4))  # flinch
    elbR = bend(shR, hR, 0.07 if f <= 105 else (-0.10 if f < 122 else 0.05))
    elbL = bend(shL, hL, -0.07)
    nurbs_set(armR, [(shR[0], -0.02, shR[1]), (elbR[0], -0.02, elbR[1]), (hR[0], -0.02, hR[1])], f)
    nurbs_set(armL, [(shL[0], -0.02, shL[1]), (elbL[0], -0.02, elbL[1]), (hL[0], -0.02, hL[1])], f)
    key(handR, "location", Vector((hR[0], -0.03, hR[1])), f); key(handL, "location", Vector((hL[0], -0.03, hL[1])), f)
    # legs (frontal walk: alternate lifts)
    liftR = max(0, math.sin(ph))*0.11*wamp; liftL = max(0, -math.sin(ph))*0.11*wamp
    spread = 0.13 + (0.04 if 80 <= f < 106 else 0)
    fR = (spread, 0.02+liftR); fL = (-spread, 0.02+liftL)
    if f >= 134: fL = (-spread-0.03*ease((f-134)/4), 0.02 + 0.06*math.sin(math.pi*min(max((f-134)/6, 0), 1)))
    kR = bend(hipR, fR, -0.045 - liftR*0.4); kL = bend(hipL, fL, 0.045 + liftL*0.4)
    nurbs_set(legR, [(hipR[0], 0.02, hipR[1]), (kR[0], 0.02, kR[1]), (fR[0], 0.02, fR[1])], f)
    nurbs_set(legL, [(hipL[0], 0.02, hipL[1]), (kL[0], 0.02, kL[1]), (fL[0], 0.02, fL[1])], f)
    key(footR, "location", Vector((fR[0]+0.03, 0.0, fR[1]+0.005)), f); key(footL, "location", Vector((fL[0]-0.03, 0.0, fL[1]+0.005)), f)
    if f == 92:
        hp = head_point(g, a)
        spike_world = Matrix.Translation((X_STOP, ROOT_Y, ROOT_Z)) @ Rz(TH2) @ Vector((hp[0], hdepth, hp[1]))

# loose spike: sticks up, gets driven, pops at f134
SP = spike_world.copy()
for f in range(1, NF+1):
    z = SP.z + 0.06; rot = Euler((0.15, 0.1, 0.3))
    loc = Vector((SP.x, SP.y, z))
    if f >= 92: loc.z = SP.z + 0.06 - 0.055*ease_out((f-92)/2)
    if f >= 134:
        t = (f-134)/FPS; v = 6.4
        loc = Vector((SP.x - 0.25*t, SP.y - 0.55*t, SP.z+0.005 + v*t - 4.9*t*t))
        rot = Euler((0.15 + 18*t, 0.1 + 7*t, 0.3))
    key(spike, "location", loc, f); key(spike, "rotation_euler", rot, f)
# dust + sparks
rnd = random.Random(4)
dparams = [(rnd.uniform(0, 6.28), rnd.uniform(0.3, 1.0), rnd.uniform(0.025, 0.06)) for _ in dust]
for i, o in enumerate(dust):
    ang, sp_, r = dparams[i]
    for f in range(88, 112):
        if f < 92: s = 0.0; loc = Vector((0, 0, -50))
        else:
            t = (f-92)/18; s = r*ease_out(min(t*2.5, 1))*(1-ease(max(t-0.5, 0)*2)); 
            loc = SP + Vector((math.cos(ang)*sp_*0.5*ease_out(t), math.sin(ang)*sp_*0.5*ease_out(t), 0.03+0.25*ease_out(t)*sp_))
        key(o, "location", loc, f); key(o, "scale", Vector((s, s, s*0.8)), f)
spk = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(1.5, 3.5)) for _ in sparks]
for i, o in enumerate(sparks):
    vx, vy, vz = spk[i]
    for f in range(90, 104):
        if f < 92 or f > 100: loc = Vector((0, 0, -50)); s = 0.0
        else:
            t = (f-92)/FPS; loc = SP + Vector((vx*t*2.2, vy*t*2.2, 0.06 + vz*t - 4.9*t*t)); s = 1.0
        key(o, "location", loc, f); key(o, "scale", Vector((s, s, s)), f)
        d = Vector((vx, vy, vz - 9.8*((f-92)/FPS))).normalized()
        o.rotation_euler = d.to_track_quat("X", "Z").to_euler(); o.keyframe_insert("rotation_euler", frame=f)
# tumbleweed rolling across the wide shot
for f in range(1, 52):
    t = (f-1)/FPS; x = -8.5; y = 5.5 - 3.6*t; z = 0.45 + abs(math.sin(t*7))*0.25
    key(tw, "location", Vector((x, y, z)), f); key(tw, "rotation_euler", Euler((t*8.0, 0, 0)), f)

# ================================================================ CAMERAS
def make_cam(name, lens, fstop, focus_obj=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_fit = "AUTO"; cd.sensor_width = 36
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.clip_start = 0.05; cd.clip_end = 2000
    o = bpy.data.objects.new(name, cd); link(o); return o
cam1 = make_cam("CAM_01_Wide", 24, 8.0); cam2 = make_cam("CAM_02_Medium", 35, 4.0)
cam3 = make_cam("CAM_03_CloseInsert", 32, 2.4); cam4 = make_cam("CAM_04_MCU", 30, 2.8)
def aim(cam, pos, target, f, roll=0.0, focus=None):
    cam.location = pos; cam.keyframe_insert("location", frame=f)
    q = (target-pos).to_track_quat("-Z", "Y"); e = q.to_euler()
    if roll: e = (q @ Matrix.Rotation(roll, 4, "Z").to_quaternion()).to_euler()
    cam.rotation_euler = e; cam.keyframe_insert("rotation_euler", frame=f)
    cam.data.dof.focus_distance = (target-pos).length if focus is None else focus
    cam.data.dof.keyframe_insert("focus_distance", frame=f)
def shake(f, f0, amp, dur=10):
    if f < f0 or f > f0+dur: return Vector((0, 0, 0))
    k = amp*math.exp(-(f-f0)/3.0)
    return Vector((noise.noise(Vector((f*0.9, 1, 0))), noise.noise(Vector((f*0.9, 2, 0))), noise.noise(Vector((f*0.9, 3, 0)))))*k
nrm2 = Vector((math.sin(TH2), -math.cos(TH2), 0))   # card normal (toward camera) in shots 2-4
tan2 = Vector((math.cos(TH2), math.sin(TH2), 0))
cpos = Vector((X_STOP, ROOT_Y, ROOT_Z))
cpos_s = lambda f: Vector((walk_x(f), ROOT_Y, ROOT_Z))
for f in range(1, NF+1):
    # SHOT 1 – wide establishing, low dolly-in + crane up, slight pan following the walker
    t = (f-1)/44
    p1 = Vector((lerp(4.6, 3.3, ease(t)), lerp(-2.15, -1.85, t), lerp(0.75, 1.25, ease(t))))
    tg1 = cpos_s(f) + Vector((-1.0, 0.35, lerp(1.75, 1.35, ease(t))))
    aim(cam1, p1, tg1, f, focus=(cpos_s(f)-p1).length)
    # SHOT 2 – medium tracking: truck right-to-left around him + gentle push-in
    t = (f-46)/42
    ang = lerp(math.radians(-14), math.radians(6), ease(t))
    dirv = (Matrix.Rotation(ang, 4, "Z") @ nrm2.to_4d()).to_3d()
    p2 = cpos + dirv*lerp(3.4, 2.9, ease(t)) + Vector((0, 0, lerp(1.05, 0.95, t)))
    tg2 = cpos + tan2*0.12 + Vector((0, 0, 0.82))
    aim(cam2, p2, tg2, f, focus=(cpos+Vector((0, 0, 0.8))-p2).length)
    # SHOT 3 – low close insert on the spike: slow dolly-in, shake on impact
    t = (f-89)/16
    dir3 = (Matrix.Rotation(math.radians(62), 4, "Z") @ nrm2.to_4d()).to_3d()
    p3 = SP + dir3*lerp(0.95, 0.78, ease(t)) + Vector((0, 0, lerp(0.30, 0.26, t))) + shake(f, 92, 0.025)
    tg3 = SP + Vector((0, 0, lerp(0.22, 0.12, ease(t)))) + tan2*0.05
    aim(cam3, p3, tg3, f, focus=(SP-p3).length)
    # SHOT 4 – medium close-up, low-angle hero push-in with slight arc, kick on the pop
    t = (f-106)/44
    ang = lerp(math.radians(10), math.radians(-2), ease(t))
    dirv = (Matrix.Rotation(ang, 4, "Z") @ nrm2.to_4d()).to_3d()
    p4 = cpos + dirv*lerp(2.25, 1.85, ease(t)) + tan2*0.18 + Vector((0, 0, 0.72)) + shake(f, 134, 0.02, 8)
    tg4 = cpos + tan2*0.22 + Vector((0, 0, lerp(1.12, 1.22, ease(t))))
    aim(cam4, p4, tg4, f, focus=(cpos+Vector((0, 0, 1.2))-p4).length)
for fc in [c.animation_data.action.fcurves for c in (cam1, cam2, cam3, cam4)]:
    pass
for name, cam, fr in (("S1", cam1, 1), ("S2", cam2, 46), ("S3", cam3, 89), ("S4", cam4, 106)):
    mk = sc.timeline_markers.new(name, frame=fr); mk.camera = cam
sc.camera = cam1

# linear interpolation for every procedural key (they are dense anyway)
for o in bpy.data.objects:
    ad = o.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
for cu in bpy.data.curves:
    ad = cu.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"

# ================================================================ RENDER SETTINGS
r = sc.render
r.engine = "CYCLES"; sc.cycles.device = "CPU"
sc.cycles.samples = A.samples; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.06
sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1
sc.cycles.transmission_bounces = 2; sc.cycles.transparent_max_bounces = 16; sc.cycles.volume_bounces = 0
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
r.use_motion_blur = True; r.motion_blur_shutter = 0.4
r.resolution_x = 1080; r.resolution_y = 1920; r.resolution_percentage = A.scale
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.compression = 30
r.filepath = os.path.join(OUT, "frames", "f_")
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
sc.view_settings.exposure = -0.55
sc.render.film_transparent = False
# atmosphere via mist pass in the compositor
vl = bpy.context.view_layer; vl.use_pass_mist = True
world.mist_settings.start = 12; world.mist_settings.depth = 160; world.mist_settings.falloff = "QUADRATIC"
sc.use_nodes = True; nt = sc.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
rl = nt.nodes.new("CompositorNodeRLayers"); comp = nt.nodes.new("CompositorNodeComposite")
mix = nt.nodes.new("CompositorNodeMixRGB"); mix.blend_type = "MIX"; mix.inputs[2].default_value = (0.95, 0.72, 0.55, 1)
mm = nt.nodes.new("CompositorNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = 0.35
nt.links.new(rl.outputs["Mist"], mm.inputs[0]); nt.links.new(mm.outputs[0], mix.inputs[0]); nt.links.new(rl.outputs["Image"], mix.inputs[1])
# soft vignette
el = nt.nodes.new("CompositorNodeEllipseMask"); el.width = 0.95; el.height = 0.75
bl_ = nt.nodes.new("CompositorNodeBlur"); bl_.size_x = 200; bl_.size_y = 200; bl_.filter_type = "FAST_GAUSS"
nt.links.new(el.outputs[0], bl_.inputs[0])
vm = nt.nodes.new("CompositorNodeMixRGB"); vm.blend_type = "MULTIPLY"; vm.inputs[0].default_value = 0.35
inv = nt.nodes.new("CompositorNodeMixRGB"); inv.blend_type = "MIX"; inv.inputs[1].default_value = (0.55, 0.45, 0.42, 1); inv.inputs[2].default_value = (1, 1, 1, 1)
nt.links.new(bl_.outputs[0], inv.inputs[0]); nt.links.new(mix.outputs[0], vm.inputs[1]); nt.links.new(inv.outputs[0], vm.inputs[2])
nt.links.new(vm.outputs[0], comp.inputs[0])

if A.save_blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "scene.blend"))
if not A.norender:
    sc.frame_start = A.start; sc.frame_end = A.end
    bpy.ops.render.render(animation=True)
print("DONE", A.start, A.end)
