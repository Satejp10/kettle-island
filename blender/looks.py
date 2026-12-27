"""Light, weather and colour: three looks, two cameras, each pair kept as its own scene in the file.
python looks.py scene.blend out.png look width samples [high|eye]      renders one
python looks.py scene.blend all.blend                                  saves a file holding all six scenes"""
import sys, os, math, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

# haze is (start, density, most) for each camera, since the eye-height one stands much closer
LOOKS = {
 'aurora': dict(title='Aurora night', sun=(.46, .62, 1.), sun_e=1.0, sun_dir=(-62, 34), sun_size=1.2, amb=.80,
    sky=[(0., (.016, .036, .085)), (.3, (.012, .024, .072)), (1., (.007, .013, .045))],
    haze=(.014, .036, .070), high=(62, .012, .8), eye=(26, .0085, .86), lamp=1.0, glow=1.0, smoke=((.075, .13, .16), .45), mirror=.58, exposure=dict(high=.86, eye=1.0)),
 'first_light': dict(title='First light', sun=(1., .62, .34), sun_e=8.4, sun_dir=(98, 15.5), sun_size=1.2, amb=.98,
    sky=[(0., (.46, .42, .47)), (.10, (.44, .45, .54)), (.30, (.27, .39, .62)), (1., (.11, .23, .50))],
    haze=(.62, .53, .54), high=(66, .0070, .72), eye=(22, .0060, .74), lamp=.45, glow=.55, smoke=((.80, .66, .60), .34), mirror=.10, exposure=dict(high=.06, eye=.0)),
 'storm': dict(title='Storm coming in', sun=(.80, .92, 1.), sun_e=1.1, sun_dir=(-38, 48), sun_size=26, amb=.62,
    sky=[(0., (.34, .47, .52)), (.4, (.30, .43, .49)), (1., (.26, .39, .46))],
    haze=(.205, .325, .370), high=(63, .029, .96), eye=(15, .029, .985), lamp=1.15, glow=1.0, smoke=((.22, .31, .34), .5), mirror=.05, exposure=dict(high=.02, eye=.12)),
}
CAMS = {'high': dict(at=(1.4, 4.5, 2.0), d=75.5, yaw=0., pitch=40, fov=37.5), 'eye': dict(pos=(3.6, -22.4, 1.80), at=(8.5, 2.0, 5.0), fov=74)}
SHARED = ('Buildings', 'Rocks', 'Trees', 'Undergrowth', 'Snow', 'Air', 'Far')

def coll(name):
    return bpy.data.collections.get(name) or bpy.data.collections.new(name)

def camera(s, name):
    c = CAMS[name]; o = bpy.data.objects.get('Camera ' + name)
    if not o:
        cam = bpy.data.cameras.new('Camera ' + name); o = bpy.data.objects.new('Camera ' + name, cam); at = Vector(c['at'])
        if 'pos' in c: pos = Vector(c['pos'])
        else: p, y = math.radians(c['pitch']), math.radians(c['yaw']); pos = at + c['d'] * Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
        o.location = pos; o.rotation_euler = (at - pos).to_track_quat('-Z', 'Y').to_euler(); cam.angle = math.radians(c['fov']); cam.clip_start = .05; cam.clip_end = 2500
    s.collection.objects.link(o); s.camera = o; return o
def cam_matrix(o): return np.array(Matrix.LocRotScale(o.location, o.rotation_euler, None))

def lamp(C, name, kind, loc, col, e, r=.2, rot=None):
    l = bpy.data.lights.new(name, kind); l.color = col; l.energy = e
    if kind == 'SUN': l.angle = math.radians(r)
    elif kind == 'AREA': l.size = r
    else: l.shadow_soft_size = r
    o = bpy.data.objects.new(name, l); o.location = loc
    if rot: o.rotation_euler = rot
    if kind == 'AREA': o.visible_glossy = False          # the ice should mirror the sky, not the lamp
    C.objects.link(o); return o

def lights(look, S):
    L = LOOKS[look]; name = 'Lights ' + L['title']; C = bpy.data.collections.get(name)
    if C: return C
    C = coll(name); az, el = (math.radians(k) for k in L['sun_dir']); d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))); k = L['lamp']; W = (1., .50, .19)
    lamp(C, 'Moon' if look == 'aurora' else 'Sun', 'SUN', (0, 0, 60), L['sun'], L['sun_e'], L['sun_size'], d.to_track_quat('Z', 'Y').to_euler())
    for i, p in enumerate(S['cabin']['lamps']): lamp(C, f'window {i + 1}', 'POINT', Vector(p) + Vector((0, 0, .1)), W, 150 * k, .22)
    lamp(C, 'porch lantern', 'POINT', S['cabin']['lantern'], W, 90 * k, .08); lamp(C, 'station window', 'POINT', S['station']['lamp'], W, 110 * k, .25); lamp(C, 'hut window', 'POINT', S['fishing']['lamp'], W, 75 * k, .15); lamp(C, 'camp fire', 'POINT', S['camp']['fire'], (1., .36, .09), 260 * k, .22)
    if look == 'aurora':
        for nm, at, col, e, r in (('aurora green', (-14, 46, 40), (.14, 1., .60), 2400, 34), ('aurora violet', (44, 24, 34), (.50, .28, 1.), 1500, 30)): lamp(C, nm, 'AREA', at, col, e, r, (Vector(at) - Vector((2, 4, 0))).to_track_quat('Z', 'Y').to_euler())
    return C

class Sky:
    def __init__(s, name):
        s.w = bpy.data.worlds.new(name); s.w.use_nodes = True; s.t = s.w.node_tree; s.n = s.t.nodes; s.l = s.t.links; s.n.clear()
        s.sp = s.n.new('ShaderNodeSeparateXYZ'); s.dir = s.n.new('ShaderNodeTexCoord').outputs['Generated']; s.l.new(s.dir, s.sp.inputs[0]); s.x, s.y, s.z = s.sp.outputs
        s.az = s.m('ARCTAN2', s.x, s.y); s.el = s.m('ARCSINE', s.z); s.lp = s.n.new('ShaderNodeLightPath'); s.show = s.m('SUBTRACT', 1, s.lp.outputs['Is Diffuse Ray'])
    def m(s, op, a, b=None, clamp=False):
        x = s.n.new('ShaderNodeMath'); x.operation = op; x.use_clamp = clamp
        for k, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[k].default_value = v
            else: s.l.new(v, x.inputs[k])
        return x.outputs[0]
    def noise(s, x, y, scale, det=2, dist=0., rough=.5):
        c = s.n.new('ShaderNodeCombineXYZ'); s.l.new(x, c.inputs[0]); 
        if y is not None: s.l.new(y, c.inputs[1])
        q = s.n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = scale; q.inputs['Detail'].default_value = det; q.inputs['Distortion'].default_value = dist; q.inputs['Roughness'].default_value = rough; s.l.new(c.outputs[0], q.inputs['Vector']); return q.outputs[0]
    def step(s, v, a, b):
        x = s.n.new('ShaderNodeMapRange'); x.interpolation_type = 'SMOOTHSTEP'; x.inputs[1].default_value = a; x.inputs[2].default_value = b; s.l.new(v, x.inputs[0]); return x.outputs[0]
    def mix(s, f, a, b):
        x = s.n.new('ShaderNodeMix'); x.data_type = 'RGBA'
        for k, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, (int, float)): x.inputs[k].default_value = v
            elif isinstance(v, tuple): x.inputs[k].default_value = (*v, 1)
            else: s.l.new(v, x.inputs[k])
        return x.outputs[2]
    def ramp(s, v, stops):
        r = s.n.new('ShaderNodeValToRGB'); s.l.new(v, r.inputs[0]); e = r.color_ramp.elements
        while len(e) > 1: e.remove(e[-1])
        for i, (p, c) in enumerate(stops): x = e[0] if i == 0 else e.new(p); x.position = p; x.color = (*c, 1)
        return r.outputs[0]
    def bg(s, col, st):
        b = s.n.new('ShaderNodeBackground')
        if isinstance(col, tuple): b.inputs[0].default_value = (*col, 1)
        else: s.l.new(col, b.inputs[0])
        if isinstance(st, (int, float)): b.inputs[1].default_value = st
        else: s.l.new(st, b.inputs[1])
        return b.outputs[0]
    def add(s, a, b): x = s.n.new('ShaderNodeAddShader'); s.l.new(a, x.inputs[0]); s.l.new(b, x.inputs[1]); return x.outputs[0]
    def out(s, sh): o = s.n.new('ShaderNodeOutputWorld'); s.l.new(sh, o.inputs[0]); return s.w

def world(look):
    L = LOOKS[look]; nm = 'Sky ' + L['title']
    if bpy.data.worlds.get(nm): return bpy.data.worlds[nm]
    k = Sky(nm); m = k.m; base = k.ramp(k.z, L['sky'])
    if look == 'first_light':                            # painted clouds, lit from low on the right
        az, el = (math.radians(q) for q in L['sun_dir']); g = m('ADD', m('MULTIPLY', k.x, math.sin(az) * math.cos(el)), m('ADD', m('MULTIPLY', k.y, math.cos(az) * math.cos(el)), m('MULTIPLY', k.z, math.sin(el)))); g = m('MULTIPLY', m('ADD', g, 1), .5)
        sky = k.ramp(k.z, [(0., (.95, .56, .34)), (.09, (.86, .55, .40)), (.24, (.50, .47, .56)), (.48, (.20, .32, .52)), (1., (.09, .18, .38))]); sky = k.mix(m('MULTIPLY', m('POWER', g, 5.), .85, True), sky, (1.25, .66, .30))
        e2 = m('MULTIPLY', k.el, 2.9); body = k.noise(k.az, e2, 2.3, 5, 1.1, .56); lit = k.noise(m('ADD', k.az, .055), m('ADD', e2, -.10), 2.3, 5, 1.1, .56); cov = m('MULTIPLY', k.step(body, .50, .575), k.step(k.el, .03, .16)); edge = k.step(m('SUBTRACT', body, lit), -.012, .045)
        cloud = k.mix(edge, (.36, .29, .37), (1.18, .70, .44)); cloud = k.mix(k.step(body, .60, .74), cloud, (.30, .27, .38)); sky = k.mix(m('MULTIPLY', cov, .92), sky, cloud)
        return k.out(k.bg(k.mix(k.show, base, sky), L['amb']))
    if look == 'storm':
        murk = k.noise(k.az, m('MULTIPLY', k.el, 2.), 1.6, 4, .8); H = L['haze']; sky = k.mix(k.step(murk, .3, .7), tuple(c * .93 for c in H), tuple(c * 1.12 for c in H)); return k.out(k.add(k.bg(k.mix(k.show, base, (0., 0., 0.)), L['amb']), k.bg(k.mix(k.show, (0., 0., 0.), sky), 1.)))
    far = m('ADD', m('MULTIPLY', k.lp.outputs['Is Diffuse Ray'], -.82), 1)               # aurora: mostly for show, only a little of it lights the snow
    sh = k.bg(base, L['amb'])
    # each curtain is a folded ribbon: a bright green hem, fading up through teal into violet
    for foot0, amp, pw, seed, tall, gate in ((-.06, .64, .95, 0., .36, 1.0), (.34, .60, .75, 5., .42, 1.2)):
        a = m('ADD', k.az, seed); fold = k.noise(a, None, 1.9, 3, 0, .55); foot = m('ADD', foot0, m('MULTIPLY', fold, amp)); d = m('SUBTRACT', k.el, foot); h = m('DIVIDE', d, tall)
        hem = k.step(d, -.012, .055); body = m('EXPONENT', m('MULTIPLY', m('MAXIMUM', h, 0), -2.3)); lean = m('ADD', a, m('MULTIPLY', k.el, .16))
        rays = m('ADD', .12, m('MULTIPLY', k.step(k.noise(lean, None, 9, 3, 0, .62), .36, .70), 1.12)); rays = m('MULTIPLY', rays, m('ADD', .55, m('MULTIPLY', k.noise(lean, None, 34, 2), .9)))
        env = m('MAXIMUM', m('SUBTRACT', m('MULTIPLY', k.noise(m('ADD', k.az, seed * 2 + 3), None, 1.7), 3.6), gate), 0); band = m('MULTIPLY', m('MULTIPLY', hem, body), m('MULTIPLY', rays, env))
        col = k.mix(k.step(h, .10, .62), (.09, 1., .40), (.07, .62, .66)); col = k.mix(k.step(h, .45, 1.35), col, (.46, .18, .92)); sh = k.add(sh, k.bg(col, m('MULTIPLY', m('MULTIPLY', band, pw), far)))
    sh = k.add(sh, k.bg((.10, .85, .48), m('MULTIPLY', m('MULTIPLY', m('EXPONENT', m('MULTIPLY', m('MAXIMUM', k.el, 0), -4.2)), .085), far)))
    v = k.n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 95; k.l.new(k.dir, v.inputs['Vector']); br = k.n.new('ShaderNodeSeparateColor'); k.l.new(v.outputs['Color'], br.inputs[0])
    st = m('MULTIPLY', m('SUBTRACT', 1, k.step(v.outputs['Distance'], .02, .085)), m('POWER', br.outputs[0], 7.)); st = m('MULTIPLY', m('MULTIPLY', st, 3.2), m('MULTIPLY', k.lp.outputs['Is Camera Ray'], k.step(k.el, .02, .2))); return k.out(k.add(sh, k.bg((.80, .90, 1.), st)))

def snowfall(name, o, seed=3):
    """flakes in depth: a fine far curtain, a middle body, a few big soft ones close to the eye; gusts bunch and bend them"""
    from lib import raw_mesh, fbm
    C = bpy.data.collections.get('Snowfall ' + name)
    if C: return C
    C = coll('Snowfall ' + name); R = np.random.default_rng(seed); M = cam_matrix(o); eye = name == 'eye'; tx = math.tan(o.data.angle / 2) * 1.06; px = 2 * tx / 1920; Z = (1.2, 46) if eye else (12, 74)
    parts = []
    for n, zr, med, sig, alo, ahi, st in ((9500, (.45, 1.), .62, .30, .25, .75, 2.2), (3600, (.12, .75), 1.15, .42, .45, .95, 3.2), (420, (.04, .30), 2.9, .38, .55, .95, 3.6), (46, (.0, .10), 11., .40, .10, .24, 2.0)):
        n = int(n * (1.9 if eye else 1.35)); u, v = R.uniform(-1, 1, n), R.uniform(-1, 1, n); z = Z[0] + (Z[1] - Z[0]) * R.uniform(*zr, n)
        g = fbm(u * 2.1 + z * .021 + 9, v * 3.0 + u * 1.3 + 4, 21, 3); k = R.random(n) < .10 + 1.5 * np.clip((g - .36) * 2.6, 0, 1); u, v, z, g = u[k], v[k], z[k], g[k]
        r = z * px * np.clip(np.exp(R.normal(math.log(med), sig, len(z))), .42, 26); bend = (fbm(u * 1.1 + 3, v * 1.4 + 8, 33, 2) - .5) * 1.9 + R.normal(0, .13, len(z)); a = (-.50 if not eye else -.34) + bend; L = r * (1.25 + (st - 1.) * R.random(len(z)) ** 1.5 * (.7 + 1.2 * np.clip(g, 0, 1)))
        parts.append((u, v, z, r, a, L, R.uniform(alo, ahi, len(z))))
    u, v, z, r, a, L, al = (np.concatenate(q) for q in zip(*parts)); n = len(z); K = 7; c = np.stack([u * tx * z, v * tx * .6 * z, -z], 1); d = np.stack([np.cos(a), np.sin(a), a * 0], 1); e = np.stack([-np.sin(a), np.cos(a), a * 0], 1)
    V = [c]; T = [al]
    for i in range(K): q = math.tau * i / K; V.append(c + d * (L * math.cos(q))[:, None] * 1.5 + e * (r * math.sin(q))[:, None] * 1.5); T.append(al * 0)
    V = np.stack(V, 1).reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; T = np.stack(T, 1).reshape(-1); b = np.arange(n)[:, None] * (K + 1); F = np.concatenate([b + [0, 1 + i, 1 + (i + 1) % K] for i in range(K)])
    ok = (V.reshape(n, K + 1, 3)[:, 0, 2] > .15); F = F[np.tile(ok, K)]; raw_mesh('snowfall ' + name, V, F, 'flake', False, dict(tint=T), C.name); return C

def veils():
    """long veils of blown snow, low over the ice"""
    from lib import link
    import mats
    C = bpy.data.collections.get('Blown snow')
    if C: return C
    C = coll('Blown snow'); R = np.random.default_rng(5); bm = bmesh.new(); lay = bm.verts.layers.float.new('tint'); a = math.atan2(-.5, .86)
    for x, y, zz, Lx, w in ((-21, -8, .6, 9, 1.6), (-13, -10, .5, 7, 1.1), (1, -8, .7, 10, 1.5), (14, -11, .6, 8, 1.3), (25, -3, .8, 9, 1.8), (27, 8, 1.0, 10, 2.2), (-27, 5, 1.0, 10, 2.), (-6, 21, 1.2, 12, 2.2), (17, 20, 1.2, 11, 2.0), (-9, 14, 12, 10, 1.9), (17, 3, 6.4, 7, 1.2), (-30, 16, 2, 12, 2.6)):
        for i in range(9):
            t = i / 8 - .5; r = w * (1 - 1.7 * abs(t)) * R.uniform(.6, 1.1) + .25; c = Vector((x + math.cos(a) * t * Lx * 1.6 + R.uniform(-.5, .5), y + math.sin(a) * t * Lx * 1.6 + R.uniform(-.5, .5), zz + R.uniform(-.2, .5)))
            for v in bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1, matrix=Matrix.Translation(c) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Diagonal((r * 2.6, r, r * .55, 1)))['verts']: v[lay] = .55
    for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new('veils'); bm.to_mesh(me); bm.free(); me.materials.append(mats.get('veil')); link('veils', me, C.name); return C

def finish(s, look):
    nm = 'Finish ' + s.name; t = bpy.data.node_groups.get(nm); s.render.compositor_device = 'CPU'
    if not t:
        t = bpy.data.node_groups.new(nm, 'CompositorNodeTree'); n = t.nodes; l = t.links; t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); rl = n.new('CompositorNodeRLayers'); rl.scene = s; o = n.new('NodeGroupOutput'); g = n.new('CompositorNodeGlare')
        g.inputs['Type'].default_value = 'Bloom'; g.inputs['Threshold'].default_value = .9 if look == 'aurora' else 1.6; g.inputs['Strength'].default_value = .35; g.inputs['Size'].default_value = .45; l.new(rl.outputs['Image'], g.inputs['Image']); l.new(g.outputs['Image'], o.inputs[0])
    s.compositing_node_group = t

def make(look, cam, w=2560, spp=64):
    L = LOOKS[look]; src = next(x for x in bpy.data.scenes if x.get('spots')); spots = json.loads(src['spots']); s = bpy.data.scenes.new(f"{L['title']} - {'from above' if cam == 'high' else 'eye height'}"); o = camera(s, cam)
    for c in SHARED: s.collection.children.link(bpy.data.collections[c])
    s.collection.children.link(lights(look, spots)); s.world = world(look)
    st, dn, mx = L[cam]
    for k, v in dict(haze_start=st, haze_density=dn, haze_max=mx, haze_height=14. if cam == 'high' else 30., haze_colour=(*L['haze'], 1.), ice_mirror=L['mirror'], lamps=L['glow'], smoke_amount=L['smoke'][1], smoke_colour=(*L['smoke'][0], 1.), veil_amount=.42 if cam == 'eye' else .30, veil_colour=(.50, .62, .66, 1.), flakes=1.).items(): s[k] = v
    if look == 'storm':
        for c in (snowfall(cam, o), veils()):
            if c.name in src.collection.children: src.collection.children.unlink(c)
            s.collection.children.link(c)
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = L['exposure'][cam]
    s.render.engine = 'CYCLES'; y = s.cycles; y.device = 'CPU'; y.samples = spp; y.use_adaptive_sampling = True; y.adaptive_threshold = .02; y.use_denoising = True; y.denoiser = 'OPENIMAGEDENOISE'
    y.max_bounces = 5; y.diffuse_bounces = 3; y.glossy_bounces = 2; y.transmission_bounces = 2; y.transparent_max_bounces = 40; y.sample_clamp_indirect = 4; y.caustics_reflective = y.caustics_refractive = False
    s.render.resolution_x = w; s.render.resolution_y = int(w * 9 / 16); s.render.resolution_percentage = 100; s.render.image_settings.file_format = 'PNG'; finish(s, look); return s

if __name__ == '__main__':
    t = time.time(); src, out = sys.argv[1:3]; bpy.ops.wm.open_mainfile(filepath=src); import mats
    if len(sys.argv) == 3:
        first = None
        for look in LOOKS:
            for cam in CAMS: s = make(look, cam); first = first or s
        if bpy.context.window: bpy.context.window.scene = first
        bpy.data.scenes.remove(next(x for x in bpy.data.scenes if x.get('spots')))
        for me in bpy.data.meshes:                       # round off invisible digits so the file packs small
            v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); k = 256 if me.name.startswith(('spruce', 'far', 'range', 'snowfall high')) else 512; me.vertices.foreach_set('co', np.round(v * k) / k)
            for at in me.attributes:
                if at.data_type == 'FLOAT' and at.name in ('tint', 'dust', 'worn', 'prints', 'rock'): q = np.empty(len(at.data), np.float32); at.data.foreach_get('value', q); at.data.foreach_set('value', np.round(q * (12 if me.name.startswith(('spruce', 'snowfall')) else 24)) / (12 if me.name.startswith(('spruce', 'snowfall')) else 24))
            me.update()
        tx = bpy.data.texts.new('Read me'); tx.write('Six scenes: three looks, each from above and from eye height on the ice.\nPick one in the scene menu at the top right, press Numpad 0 for its camera, then F12 to render (Cycles).\nHaze, lamps, smoke and ice shine for each look are Custom Properties on its scene.\nEverything was built by Python scripts, with no image files.\n'); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True); print('saved', [x.name for x in bpy.data.scenes], round(os.path.getsize(out) / 1e6, 1), 'MB'); sys.exit()
    look, w, spp = sys.argv[3], int(sys.argv[4]), int(sys.argv[5]); cam = sys.argv[6] if len(sys.argv) > 6 else 'high'; s = make(look, cam, w, spp); rr = s.render
    if bpy.context.window: bpy.context.window.scene = s
    [bpy.data.scenes.remove(x) for x in list(bpy.data.scenes) if x.name != s.name]; bpy.context.view_layer.update()
    if os.environ.get('CROP'): a = [float(k) for k in os.environ['CROP'].split(',')]; rr.use_border = rr.use_crop_to_border = True; rr.border_min_x, rr.border_max_x, rr.border_min_y, rr.border_max_y = a[0], a[2], 1 - a[3], 1 - a[1]
    rr.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True); print(look, cam, round(time.time() - t, 1), 's')
