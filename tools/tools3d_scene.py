# Photoreal drafting tools for the portfolio desk. Run: blender -b -P scene.py -- <outdir> <which> <samples>
import bpy, bmesh, math, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
OUT, WHICH, SAMPLES = argv[0], argv[1], int(argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
ACG = os.path.join(HERE, '..', 'acgdl')
PXCM = 72                                    # render pixels per cm

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
try:
    sc.cycles.device = 'GPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try: prefs.compute_device_type = t; prefs.get_devices(); break
        except Exception: pass
    for d in prefs.devices: d.use = True
    if not any(d.use and d.type != 'CPU' for d in prefs.devices): sc.cycles.device = 'CPU'
except Exception: sc.cycles.device = 'CPU'
sc.render.film_transparent = True
sc.cycles.film_transparent_glass = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
sc.cycles.max_bounces = 12; sc.cycles.transmission_bounces = 12

# world: soft warm room light
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
_env = w.node_tree.nodes.new('ShaderNodeTexEnvironment'); _env.image = bpy.data.images.load(os.path.join(HERE, 'studio.hdr'))
_map = w.node_tree.nodes.new('ShaderNodeMapping'); _tc = w.node_tree.nodes.new('ShaderNodeTexCoord')
_map.inputs['Rotation'].default_value = (0, 0, math.radians(140))
w.node_tree.links.new(_tc.outputs['Generated'], _map.inputs['Vector']); w.node_tree.links.new(_map.outputs['Vector'], _env.inputs['Vector'])
w.node_tree.links.new(_env.outputs['Color'], w.node_tree.nodes['Background'].inputs['Color'])
w.node_tree.nodes['Background'].inputs['Strength'].default_value = .9
# key: warm desk lamp, top-left (matches the page's lamp)
ld = bpy.data.lights.new('key', 'AREA'); ld.size = 30; ld.energy = 5e5; ld.color = (1, .9, .78)
lo = bpy.data.objects.new('key', ld); sc.collection.objects.link(lo)
lo.location = (-60, 70, 110); lo.rotation_euler = (Vector((0, 0, 0)) - lo.location).to_track_quat('-Z', 'Y').to_euler()
# fill: cool, opposite
fd = bpy.data.lights.new('fill', 'AREA'); fd.size = 60; fd.energy = 4e4; fd.color = (.85, .9, 1)
fo = bpy.data.objects.new('fill', fd); sc.collection.objects.link(fo)
fo.location = (70, -50, 90); fo.rotation_euler = (Vector((0, 0, 0)) - fo.location).to_track_quat('-Z', 'Y').to_euler()

def img(path, non_color=False):
    i = bpy.data.images.load(path, check_existing=True)
    if non_color: i.colorspace_settings.name = 'Non-Color'
    return i
def mat(name, base=(.8, .8, .8), metal=0, rough=.5, coat=0, trans=0, ior=1.45, alpha=1, spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough; b.inputs['IOR'].default_value = ior
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Transmission Weight'].default_value = trans
    b.inputs['Alpha'].default_value = alpha
    return m, b
def link(m, a, b): m.node_tree.links.new(a, b)
def sk(n, ident, out=False):
    for x in (n.outputs if out else n.inputs):
        if x.identifier == ident: return x
    raise KeyError(ident)
def node(m, t, **kw):
    n = m.node_tree.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def bump(m, b, height_socket, strength=.3, dist=.02):
    bn = node(m, 'ShaderNodeBump'); bn.inputs['Strength'].default_value = strength; bn.inputs['Distance'].default_value = dist
    link(m, height_socket, bn.inputs['Height']); link(m, bn.outputs['Normal'], b.inputs['Normal'])
def overlay_print(m, b, path, uvname=None, base_rgb=None):
    """mix printed ink (RGBA image) over the base colour"""
    t = node(m, 'ShaderNodeTexImage'); t.image = img(path); t.extension = 'CLIP'
    if uvname:
        u = node(m, 'ShaderNodeUVMap'); u.uv_map = uvname; link(m, u.outputs['UV'], t.inputs['Vector'])
    mix = node(m, 'ShaderNodeMix'); mix.data_type = 'RGBA'
    sk(mix, 'A_Color').default_value = (*base_rgb, 1)
    link(m, t.outputs['Alpha'], sk(mix, 'Factor_Float')); link(m, t.outputs['Color'], sk(mix, 'B_Color'))
    link(m, sk(mix, 'Result_Color', True), b.inputs['Base Color'])
    return t
def obj_from_bm(name, bm, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for m in mats: me.materials.append(m)
    return o
def smooth(o, angle=40):
    for p in o.data.polygons: p.use_smooth = True
    try:
        mod = o.modifiers.new('as', 'NODES')
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_add_node_group(asset_library_type='ESSENTIALS', asset_library_identifier='', relative_asset_identifier='geometry_nodes\\smooth_by_angle.blend\\NodeTree\\Smooth by Angle')
    except Exception: pass
def bevel(o, w=.03, seg=3):
    md = o.modifiers.new('bv', 'BEVEL'); md.width = w; md.segments = seg; md.limit_method = 'ANGLE'
def ground(size):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    g = bpy.context.active_object; g.is_shadow_catcher = True
    g.data.materials.append(mat('floor', base=(.07, .06, .055), rough=.75)[0]); return g

objs = {}
# ---------------- triangular architect's scale ruler (30 cm, anodised aluminium, printed scales) -------------
def build_ruler():
    L, s = 30.0, 3.0                               # length, triangle side
    h = s * math.sqrt(3) / 2
    # lying on one face: cross-section points (y, z)
    A, B, C = (-s / 2, 0), (s / 2, 0), (0, h)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    def quad(p, q, mi, flip=False):              # face between edge p->q extruded along x, uv v across the face
        vs = [bm.verts.new((x, *pt)) for x, pt in ((0, p), (L, p), (L, q), (0, q))]
        f = bm.faces.new(vs if not flip else vs[::-1]); f.material_index = mi
        uvs = [(0, 1), (1, 1), (1, 0), (0, 0)]
        if flip: uvs = uvs[::-1]
        for lp, u in zip(f.loops, uvs): lp[uv].uv = u
        return f
    quad(A, B, 2, True)            # bottom
    quad(B, C, 0)                  # right face (seen from top, faces +y side)
    lf = quad(C, A, 1, False)      # left face
    for lp in lf.loops: lp[uv].uv = (1 - lp[uv].uv[0], 1 - lp[uv].uv[1])   # read from the far side, ticks on its outer edge
    for x, rev in ((0, True), (L, False)):
        vs = [bm.verts.new((x, *pt)) for pt in (A, B, C)]
        f = bm.faces.new(vs[::-1] if rev else vs); f.material_index = 3
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.normal_update()
    mats = []
    for k, pr in enumerate(('ruler_a.png', 'ruler_b.png')):
        m, b = mat('al%d' % k, base=(.72, .73, .72), metal=.9, rough=.3)
        overlay_print(m, b, os.path.join(HERE, pr), base_rgb=(.72, .73, .72))
        b.inputs['Anisotropic'].default_value = .6
        # brushed: fine noise stretched along x
        tc = node(m, 'ShaderNodeTexCoord'); mp = node(m, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.4, 60, 60)
        nz = node(m, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 8
        link(m, tc.outputs['Object'], mp.inputs['Vector']); link(m, mp.outputs['Vector'], nz.inputs['Vector'])
        bump(m, b, nz.outputs['Fac'], .08, .01)
        mats.append(m)
    mats.append(mat('albot', base=(.7, .7, .7), metal=.8, rough=.4)[0])
    mats.append(mat('cap', base=(.06, .06, .065), rough=.35, coat=.4)[0])   # black end caps
    o = obj_from_bm('ruler', bm, mats); bevel(o, .06, 3)
    for p in o.data.polygons: p.use_smooth = False
    o.location = (-L / 2, 0, 0)
    return o, (L + 4, s + 4)
# ---------------- drafting clutch pencil ----------------
def build_pencil():
    parts = []
    def cyl(r1, r2, x0, x1, m, verts=48):
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=x1 - x0, location=((x0 + x1) / 2, 0, .42), rotation=(0, math.pi / 2, 0))
        o = bpy.context.active_object; o.data.materials.append(m)
        for p in o.data.polygons: p.use_smooth = True
        parts.append(o); return o
    lac, lb = mat('lacquer', base=(.018, .018, .02), rough=.18, coat=1)
    lb.inputs['Coat Roughness'].default_value = .05
    chrome, cb = mat('chrome', base=(.92, .92, .9), metal=1, rough=.12)
    knurl, kb = mat('knurl', base=(.5, .5, .49), metal=1, rough=.42)
    # diamond knurl in cylinder coordinates: two helices, z along the grip, theta around it
    tc = node(knurl, 'ShaderNodeTexCoord'); sp = node(knurl, 'ShaderNodeSeparateXYZ')
    link(knurl, tc.outputs['Object'], sp.inputs['Vector'])
    def M(op, a, b=None, c=None):
        n = node(knurl, 'ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: link(knurl, v, n.inputs[i])
        return n.outputs['Value']
    th = M('ARCTAN2', sp.outputs['Y'], sp.outputs['X'])
    zz = M('MULTIPLY', sp.outputs['Z'], 60.0)
    t2 = M('MULTIPLY', th, 12.0)
    u = M('SINE', M('ADD', zz, t2)); v = M('SINE', M('SUBTRACT', zz, t2))
    val = M('MULTIPLY_ADD', M('MULTIPLY', M('ABSOLUTE', u), M('ABSOLUTE', v)), 1.0, 0.0)
    class _O: pass
    mx = _O(); mx.outputs = {'Value': val}
    bump(knurl, kb, mx.outputs['Value'], 1, .06)
    # grooves read darker too: cross-hatch colour from the same pattern
    gm = node(knurl, 'ShaderNodeMix'); gm.data_type = 'RGBA'
    sk(gm, 'A_Color').default_value = (.16, .16, .16, 1); sk(gm, 'B_Color').default_value = (.62, .62, .6, 1)
    link(knurl, mx.outputs['Value'], sk(gm, 'Factor_Float')); link(knurl, sk(gm, 'Result_Color', True), kb.inputs['Base Color'])
    brass, _ = mat('brass', base=(.78, .56, .33), metal=1, rough=.22)
    lead, _ = mat('lead', base=(.04, .04, .045), metal=.6, rough=.35)
    r = .4
    cyl(r * .95, r * .95, 0, .5, chrome)          # push cap
    cyl(r, r, .5, 9.5, lac)                       # body
    cyl(r * 1.01, r * 1.01, 7.6, 7.9, brass)      # grade ring
    cyl(r * 1.04, r * 1.04, 9.5, 13.2, knurl, 96) # knurled grip
    cyl(r * 1.0, r * .32, 13.2, 14.6, chrome, 64) # cone
    cyl(.08, .08, 14.6, 15.1, chrome, 24)         # sleeve
    cyl(.035, .03, 15.1, 15.55, lead, 16)         # lead
    # pocket clip
    bpy.ops.mesh.primitive_cube_add(size=1, location=(3.3, 0, .42 + r + .07)); cl = bpy.context.active_object
    cl.scale = (5.2, .22, .06); cl.data.materials.append(chrome); bevel(cl, .03, 3); parts.append(cl)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.13, location=(5.85, 0, .42 + r + .05)); b2 = bpy.context.active_object
    b2.scale = (1.4, 1, .6); b2.data.materials.append(chrome); parts.append(b2)
    for p in parts: p.location.x -= 7.8
    return parts, (15.6 + 3, 2.6)
# ---------------- 45° acrylic set square ----------------
def build_square():
    a, t = 20.0, .3
    k = 3.2; e = a - k * 3.6
    bm = bmesh.new()
    outer = [(0, 0), (a, 0), (0, a)]
    inner = [(k, k), (k + e, k), (k, k + e)]
    vo = [bm.verts.new((x, y, 0)) for x, y in outer]; vi = [bm.verts.new((x, y, 0)) for x, y in inner]
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((vo[i], vo[j], vi[j], vi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    for v in [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]: v.co.z += t
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    acr, ab = mat('acrylic', base=(.66, .84, .8), rough=.03, trans=.9, ior=1.49)
    ab.inputs['Coat Weight'].default_value = 0
    o = obj_from_bm('square', bm, [acr]); bevel(o, .05, 3)
    # printed scale: a thin film on top
    bpy.ops.mesh.primitive_plane_add(size=a, location=(a / 2, a / 2, t + .004)); pl = bpy.context.active_object
    pm = bpy.data.materials.new('sqprint'); pm.use_nodes = True; nt = pm.node_tree
    pb = nt.nodes['Principled BSDF']; pb.inputs['Base Color'].default_value = (.97, .97, .96, 1); pb.inputs['Roughness'].default_value = .5
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img(os.path.join(HERE, 'square.png')); ti.extension = 'CLIP'
    nt.links.new(ti.outputs['Alpha'], pb.inputs['Alpha'])
    pl.data.materials.append(pm)
    # flip uv v so the print's top-left sits at the right angle corner (0,0)
    for lp in pl.data.loops: pass
    o.location = pl.location = (-a / 2, -a / 2, 0); pl.location.z = t + .004
    pl.location.x = 0; pl.location.y = 0
    return [o, pl], (a + 3, a + 3)
# ---------------- roll of tracing paper ----------------
def build_roll():
    L, R = 33.0, 1.7
    paper, pb = mat('tpaper', base=(.74, .72, .67), rough=.6)
    pb.inputs['Subsurface Weight'].default_value = .25; pb.inputs['Subsurface Radius'].default_value = (.3, .3, .25)
    tx = node(paper, 'ShaderNodeTexImage'); tx.image = img(os.path.join(ACG, 'Paper006', 'Paper006_2K-JPG_Color.jpg'))
    lab = node(paper, 'ShaderNodeTexImage'); lab.image = img(os.path.join(HERE, 'roll.png')); lab.extension = 'CLIP'
    tco = node(paper, 'ShaderNodeTexCoord'); sep = node(paper, 'ShaderNodeSeparateXYZ'); cmb = node(paper, 'ShaderNodeCombineXYZ')
    mu = node(paper, 'ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'; mu.inputs[1].default_value = 1 / L; mu.inputs[2].default_value = .5
    mv = node(paper, 'ShaderNodeMath'); mv.operation = 'MULTIPLY_ADD'; mv.inputs[1].default_value = 1 / (2.2 * R); mv.inputs[2].default_value = .5
    link(paper, tco.outputs['Object'], sep.inputs['Vector']); link(paper, sep.outputs['Z'], mu.inputs[0]); link(paper, sep.outputs['Y'], mv.inputs[0])
    link(paper, mu.outputs['Value'], cmb.inputs['X']); link(paper, mv.outputs['Value'], cmb.inputs['Y']); link(paper, cmb.outputs['Vector'], lab.inputs['Vector'])
    mix = node(paper, 'ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; sk(mix, 'Factor_Float').default_value = 0
    sk(mix, 'A_Color').default_value = (.76, .74, .69, 1)
    link(paper, tx.outputs['Color'], sk(mix, 'B_Color'))
    mix2 = node(paper, 'ShaderNodeMix'); mix2.data_type = 'RGBA'
    link(paper, sk(mix, 'Result_Color', True), sk(mix2, 'A_Color')); link(paper, lab.outputs['Color'], sk(mix2, 'B_Color')); link(paper, lab.outputs['Alpha'], sk(mix2, 'Factor_Float'))
    link(paper, sk(mix2, 'Result_Color', True), pb.inputs['Base Color'])
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=R, depth=L, location=(0, 0, R), rotation=(0, math.pi / 2, 0))
    c = bpy.context.active_object
    for p in c.data.polygons: p.use_smooth = abs(p.normal.x) < .5
    # rotate the label towards the camera: the cylinder's uv seam runs along -z after rotation; turn about x
    endm, eb = mat('rollend', base=(.9, .88, .82), rough=.7)
    et = node(endm, 'ShaderNodeTexImage'); et.image = img(os.path.join(HERE, 'roll_end.png'))
    link(endm, et.outputs['Color'], eb.inputs['Base Color'])
    c.data.materials.append(paper); c.data.materials.append(endm)
    for p in c.data.polygons:
        if abs(p.normal.x) > .5: p.material_index = 1
    # cardboard core
    core, _ = mat('core', base=(.42, .3, .19), rough=.8)
    hole, _ = mat('hole', base=(.02, .015, .01), rough=1)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=.62, depth=.06, location=(sx * (L / 2 + .01), 0, R), rotation=(0, math.pi / 2, 0))
        o = bpy.context.active_object; o.data.materials.append(core)
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=.5, depth=.08, location=(sx * (L / 2 + .02), 0, R), rotation=(0, math.pi / 2, 0))
        o = bpy.context.active_object; o.data.materials.append(hole)
    # loose sheet edge: a thin step wrapping part of the roll
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=R + .012, depth=L - .02, location=(0, 0, R), rotation=(0, math.pi / 2, 0))
    lip = bpy.context.active_object; lip.data.materials.append(paper)
    bm = bmesh.new(); bm.from_mesh(lip.data)
    kill = [f for f in bm.faces if not (f.calc_center_median().z - 0 > R * .2 and f.calc_center_median().y > -R * .1) or abs(f.normal.x) > .5]
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(lip.data); bm.free()
    for p in lip.data.polygons: p.use_smooth = True
    sol = lip.modifiers.new('s', 'SOLIDIFY'); sol.thickness = .01
    return None, (L + 4, 2 * R + 4)

builders = {'ruler': build_ruler, 'pencil': build_pencil, 'square': build_square, 'roll': build_roll}
_, (W, H) = builders[WHICH]()
if WHICH == 'roll': sc.view_settings.exposure = -1.1
ground(200)
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = max(W, H)
co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); co.location = (0, 0, 100); sc.camera = co
sc.render.resolution_x = int(W * PXCM); sc.render.resolution_y = int(H * PXCM); sc.render.resolution_percentage = 100
sc.render.filepath = os.path.join(OUT, WHICH + '.png')
if os.environ.get('DBG'): exec(open(os.path.join(HERE,'dbg.py')).read()); sys.exit()
bpy.ops.render.render(write_still=True)
print('RENDERED', WHICH, sc.render.resolution_x, sc.render.resolution_y, sc.cycles.device)
