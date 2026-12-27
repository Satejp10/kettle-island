"""Painted-looking materials. Each is a flat colour pair with soft patches, frost on top faces and shared air haze."""
import bpy
_c = {}
def reset(): _c.clear()

def air_group():
    g = bpy.data.node_groups.get('Air')
    if g: return g
    g = bpy.data.node_groups.new('Air', 'ShaderNodeTree')
    g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader')
    g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    n = g.nodes; l = g.links
    i = n.new('NodeGroupInput'); o = n.new('NodeGroupOutput'); cam = n.new('ShaderNodeCameraData'); lp = n.new('ShaderNodeLightPath'); geo = n.new('ShaderNodeNewGeometry')
    def val(name, v): x = n.new('ShaderNodeAttribute'); x.attribute_type = 'VIEW_LAYER'; x.attribute_name = name; return x.outputs['Fac']
    def m(op, a, b=None, clamp=False):
        x = n.new('ShaderNodeMath'); x.operation = op; x.use_clamp = clamp
        for k, s in enumerate((a, b)):
            if s is None: continue
            if isinstance(s, (int, float)): x.inputs[k].default_value = s
            else: l.new(s, x.inputs[k])
        return x.outputs[0]
    start = val('haze_start', 60); dens = val('haze_density', .006); mx = val('haze_max', .9); fall = val('haze_height', 14)
    sep = n.new('ShaderNodeSeparateXYZ'); l.new(geo.outputs['Position'], sep.inputs[0])
    d = m('MAXIMUM', m('SUBTRACT', cam.outputs['View Distance'], start), 0)
    hz = m('POWER', 2.718, m('MULTIPLY', m('DIVIDE', m('MAXIMUM', sep.outputs[2], 0), fall), -1))
    f = m('SUBTRACT', 1, m('POWER', 2.718, m('MULTIPLY', m('MULTIPLY', d, dens), m('MULTIPLY', m('ADD', hz, .35), -1))))
    f = m('MULTIPLY', m('MULTIPLY', f, mx), lp.outputs['Is Camera Ray'])
    em = n.new('ShaderNodeEmission'); hc = n.new('ShaderNodeAttribute'); hc.attribute_type = 'VIEW_LAYER'; hc.attribute_name = 'haze_colour'; l.new(hc.outputs['Color'], em.inputs[0])
    mix = n.new('ShaderNodeMixShader'); l.new(f, mix.inputs[0]); l.new(i.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], o.inputs[0])
    return g

class T:
    def __init__(s, name):
        s.mat = bpy.data.materials.new(name); s.mat.use_nodes = True; s.t = s.mat.node_tree; s.t.nodes.clear(); s.n = s.t.nodes; s.l = s.t.links
    def new(s, k, **kw):
        x = s.n.new(k)
        for a, b in kw.items(): setattr(x, a, b)
        return x
    def math(s, op, a, b=None, clamp=False):
        x = s.new('ShaderNodeMath', operation=op, use_clamp=clamp)
        for k, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[k].default_value = v
            else: s.l.new(v, x.inputs[k])
        return x.outputs[0]
    def mix(s, f, a, b):
        x = s.new('ShaderNodeMix', data_type='RGBA')
        for k, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, (int, float)): x.inputs[k].default_value = v
            elif isinstance(v, tuple): x.inputs[k].default_value = (*v[:3], 1)
            else: s.l.new(v, x.inputs[k])
        return x.outputs[2]
    def noise(s, scale, detail=2, stretch=None, space='pos', dist=0., rough=.5):
        if space == 'pos': c = s.new('ShaderNodeNewGeometry').outputs['Position']
        else: c = s.new('ShaderNodeTexCoord').outputs['Object']
        if stretch:
            mp = s.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; s.l.new(c, mp.inputs[0]); c = mp.outputs[0]
        x = s.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Distortion'].default_value = dist; x.inputs['Roughness'].default_value = rough
        s.l.new(c, x.inputs['Vector']); return x.outputs[0]
    def step(s, v, a, b):
        x = s.new('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); x.inputs[1].default_value = a; x.inputs[2].default_value = b; s.l.new(v, x.inputs[0]); return x.outputs[0]
    def look(s, n, out='Fac'): return s.new('ShaderNodeAttribute', attribute_type='VIEW_LAYER', attribute_name=n).outputs[out]
    def attr(s, n): return s.new('ShaderNodeAttribute', attribute_name=n).outputs['Fac']
    def out(s, sh):
        g = s.new('ShaderNodeGroup'); g.node_tree = air_group(); s.l.new(sh, g.inputs[0])
        o = s.new('ShaderNodeOutputMaterial'); s.l.new(g.outputs[0], o.inputs[0]); return s.mat
    def bsdf(s, col, rough=.9, spec=.15, **kw):
        b = s.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
        if isinstance(col, tuple): b.inputs['Base Color'].default_value = (*col[:3], 1)
        else: s.l.new(col, b.inputs['Base Color'])
        return b

SNOW = (.80, .83, .87)
# name: dark, light, roughness, frost on top faces, patch size, stretch
P = {
 'rock':     ((.010, .016, .028), (.105, .118, .145), .85, .55, .55, (1, 1, 2.2)),
 'rockwarm': ((.028, .021, .021), (.150, .118, .102), .85, .5, .6, (1, 1, 2.2)),
 'stone':    ((.050, .052, .058), (.200, .195, .190), .9, .55, 1.6, None),
 'log':      ((.042, .024, .014), (.150, .088, .050), .8, .5, 1.6, None),
 'logend':   ((.180, .110, .060), (.360, .240, .140), .8, .3, 2.5, None),
 'wood':     ((.050, .034, .024), (.175, .120, .082), .85, .5, 2.0, None),
 'greywood': ((.075, .072, .070), (.230, .215, .200), .9, .55, 1.8, None),
 'shingle':  ((.034, .026, .024), (.105, .080, .068), .85, .30, 1.8, None),
 'char':     ((.007, .007, .008), (.040, .036, .036), .9, .45, 1.8, None),
 'red':      ((.150, .022, .014), (.330, .060, .034), .75, .4, 1.6, None),
 'green':    ((.030, .062, .050), (.080, .135, .105), .75, .4, 1.6, None),
 'blue':     ((.030, .060, .100), (.085, .150, .215), .7, .4, 1.6, None),
 'cream':    ((.300, .260, .190), (.520, .460, .350), .8, .3, 1.6, None),
 'rust':     ((.080, .034, .018), (.230, .098, .046), .7, .4, 1.4, None),
 'metal':    ((.045, .050, .056), (.150, .160, .170), .45, .35, 1.4, None),
 'rope':     ((.120, .085, .050), (.240, .180, .110), .9, .3, 3.0, None),
 'cloth':    ((.200, .150, .100), (.380, .300, .210), .95, .4, 2.0, None),
 'bark':     ((.020, .017, .017), (.075, .060, .052), .95, .4, 1.6, (1, 1, .35)),
 'deadbark': ((.055, .048, .046), (.170, .150, .138), .95, .45, 1.8, (1, 1, .35)),
 'birch':    ((.330, .310, .290), (.640, .620, .590), .85, .3, 2.6, (1, 1, 3.)),
 'grass':    ((.200, .140, .070), (.430, .320, .170), .9, .0, 1.5, None),
 'reed':     ((.150, .095, .050), (.330, .230, .130), .9, .0, 1.5, None),
 'berry':    ((.300, .018, .010), (.520, .050, .020), .5, .0, 3., None),
 'crow':     ((.004, .004, .006), (.020, .021, .026), .6, .0, 3., None),
 'fur':      ((.080, .058, .042), (.210, .160, .115), .95, .25, 2.5, None),
}
def get(name):
    if name in _c and _c[name].name in bpy.data.materials: return _c[name]
    f = {'snow': snow, 'terrain': terrain, 'ice': ice, 'needle': needle, 'needlesnow': needlesnow, 'glow': glow, 'icicle': icicle, 'fire': fire, 'smoke': smoke, 'veil': smoke, 'hill': hill, 'lampglow': lampglow, 'flake': flake}.get(name)
    m = f(name) if f else paint(name, *P[name]); _c[name] = m; return m

def paint(name, dark, light, rough, frost, scale, stretch):
    t = T(name)
    a = t.noise(scale, 3, stretch, 'obj', .6); a = t.step(a, .33, .67)
    k = t.math('ADD', t.math('MULTIPLY', t.attr('tint'), .62), t.math('MULTIPLY', a, .38), True)
    col = t.mix(k, dark, light)
    if name.startswith('rock'):
        b = t.step(t.noise(1.0, 4, (.35, .35, 5.5), 'pos', .5), .50, .60); col = t.mix(t.math('MULTIPLY', b, .42), col, tuple(k * .35 for k in dark))
        k2 = t.step(t.noise(3.4, 5, (.55, .55, 2.6), 'pos', 1.3, .62), .30, .72); col = t.mix(t.math('MULTIPLY', t.math('SUBTRACT', 1, k2), .55), col, tuple(k * .55 for k in dark))      # dry-brush strokes
        k3 = t.step(t.noise(7.5, 4, (.5, .5, 1.8), 'pos', .8), .60, .70); col = t.mix(t.math('MULTIPLY', k3, .28), col, tuple(k * 1.7 for k in light))
        e = t.step(t.noise(2.2, 4, (1.6, 1.6, .5), 'pos', .9), .58, .70); col = t.mix(t.math('MULTIPLY', e, .35), col, tuple(k * 1.35 for k in light))
    if frost:
        nz = t.new('ShaderNodeSeparateXYZ'); t.l.new(t.new('ShaderNodeNewGeometry').outputs['True Normal'], nz.inputs[0])
        f = t.math('MULTIPLY', t.step(nz.outputs[2], .45, .95), t.step(t.noise(2.6, 3, None, 'pos'), .30, .62))
        col = t.mix(t.math('MULTIPLY', f, frost * 1.5, True), col, SNOW)
    return t.out(t.bsdf(col, rough).outputs[0])

def snow(name):
    t = T(name)
    a = t.step(t.noise(.55, 3, (1, 1.7, 1), 'pos', .8), .3, .7)
    col = t.mix(a, (.745, .785, .845), (.86, .875, .895))
    return t.out(t.bsdf(col, .75, .2).outputs[0])

def terrain(name):
    """snow, with bare ground where it is steep or trodden"""
    t = T(name)
    a = t.step(t.noise(.35, 3, (1, 2.2, 1), 'pos', 1.0), .3, .7)
    col = t.mix(a, (.735, .775, .84), (.86, .875, .895))
    r = t.mix(t.step(t.noise(1.1, 3, (1, 1, 2.5)), .35, .65), (.022, .026, .036), (.095, .098, .11))
    k = t.math('ADD', t.attr('rock'), t.math('MULTIPLY', t.math('SUBTRACT', t.noise(2.2, 3), .5), .7))
    col = t.mix(t.step(k, .49, .53), col, r)
    col = t.mix(t.math('MULTIPLY', t.attr('worn'), .30), col, (.50, .53, .60))
    col = t.mix(t.math('MULTIPLY', t.attr('prints'), .72), col, (.30, .38, .52))
    b = t.bsdf(col, .8, .2); bm = t.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = .38; bm.inputs['Distance'].default_value = .05      # grain and small wind marks
    rt = t.new('ShaderNodeMapping'); rt.inputs['Rotation'].default_value = (0, 0, .53); rt.inputs['Scale'].default_value = (1.1, 5.2, 1); t.l.new(t.new('ShaderNodeNewGeometry').outputs['Position'], rt.inputs[0]); nz = t.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.15; nz.inputs['Detail'].default_value = 5; nz.inputs['Distortion'].default_value = .7; t.l.new(rt.outputs[0], nz.inputs['Vector'])
    t.l.new(nz.outputs[0], bm.inputs['Height']); t.l.new(bm.outputs[0], b.inputs['Normal']); return t.out(b.outputs[0])

def ice(name):
    t = T(name)
    pos = t.new('ShaderNodeNewGeometry').outputs['Position']
    # bend the crack pattern so it does not look like cells
    nn = t.new('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value = .16; nn.inputs['Detail'].default_value = 3; t.l.new(pos, nn.inputs['Vector'])
    vm = t.new('ShaderNodeVectorMath', operation='SCALE'); vm.inputs['Scale'].default_value = 6.5; t.l.new(nn.outputs['Color'], vm.inputs[0])
    va = t.new('ShaderNodeVectorMath', operation='ADD'); t.l.new(pos, va.inputs[0]); t.l.new(vm.outputs[0], va.inputs[1])
    def crack(scale, w0, w1, stretch):
        mp = t.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; t.l.new(va.outputs[0], mp.inputs[0])
        v = t.new('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', voronoi_dimensions='2D'); v.inputs['Scale'].default_value = scale; t.l.new(mp.outputs[0], v.inputs['Vector'])
        x = t.new('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); x.inputs[1].default_value = w0; x.inputs[2].default_value = w1; x.inputs[3].default_value = 1; x.inputs[4].default_value = 0; t.l.new(v.outputs[0], x.inputs[0]); return x.outputs[0]
    deep = t.step(t.noise(.11, 3, None, 'pos', .8), .30, .72)
    col = t.mix(deep, (.006, .030, .044), (.030, .098, .122))
    col = t.mix(t.math('MULTIPLY', t.step(t.noise(.45, 4, (1, .5, 1), 'pos', 1.2), .52, .74), .45), col, (.22, .34, .39))
    big = crack(.13, .004, .013, (1, .7, 1)); halo = crack(.13, .0, .16, (1, .7, 1)); fine = crack(.55, .002, .022, (.8, 1.2, 1))
    fine = t.math('MULTIPLY', fine, t.step(t.noise(.3, 2), .50, .62))
    col = t.mix(t.math('MULTIPLY', halo, .16), col, (.35, .48, .53))
    col = t.mix(t.math('MULTIPLY', fine, .50), col, (.52, .64, .69))
    col = t.mix(t.math('MULTIPLY', big, .85), col, (.72, .80, .84))
    dust = t.math('ADD', t.attr('dust'), t.math('MULTIPLY', t.math('SUBTRACT', t.noise(1.5, 4, (.6, 1.8, 1), 'pos', .5), .5), .9))
    dust = t.step(dust, .28, .80)
    col = t.mix(dust, col, SNOW)
    b = t.bsdf(col, .2, .5)
    rr = t.new('ShaderNodeMapRange'); rr.inputs[3].default_value = .13; rr.inputs[4].default_value = .8; t.l.new(dust, rr.inputs[0]); t.l.new(rr.outputs[0], b.inputs['Roughness'])
    # a little more mirror than real ice, so the sky reads in it
    gl = t.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .025; gl.inputs[0].default_value = (.85, .95, 1, 1)
    mx = t.new('ShaderNodeMixShader'); inv = t.math('SUBTRACT', 1, dust)
    t.l.new(t.math('MULTIPLY', inv, t.look('ice_mirror')), mx.inputs[0]); t.l.new(b.outputs[0], mx.inputs[1]); t.l.new(gl.outputs[0], mx.inputs[2])
    return t.out(mx.outputs[0])

def needle(name):
    t = T(name); r = t.new('ShaderNodeObjectInfo').outputs['Random']
    a = t.mix(r, (.016, .030, .034), (.030, .046, .042)); b = t.mix(r, (.050, .085, .090), (.080, .110, .098))
    return t.out(t.bsdf(t.mix(t.attr('tint'), a, b), .9, .1).outputs[0])
def needlesnow(name):
    t = T(name); r = t.new('ShaderNodeObjectInfo').outputs['Random']
    a = t.mix(r, (.44, .53, .60), (.60, .66, .71)); b = t.mix(r, (.74, .79, .84), (.84, .86, .885))
    return t.out(t.bsdf(t.mix(t.attr('tint'), a, b), .8, .1).outputs[0])
def _emit(name, col, power, quiet=True):
    t = T(name); e = t.new('ShaderNodeEmission'); e.name = 'Glow'
    if isinstance(col, tuple): e.inputs[0].default_value = (*col, 1)
    else: t.l.new(col(t), e.inputs[0])
    t.l.new(t.math('MULTIPLY', t.look('lamps'), power), e.inputs[1])
    if quiet:       # seen by the eye and in the ice, but the light itself comes from real lamps
        lp = t.new('ShaderNodeLightPath'); d = t.new('ShaderNodeBsdfDiffuse'); m = t.new('ShaderNodeMixShader')
        t.l.new(t.math('MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray']), m.inputs[0]); t.l.new(d.outputs[0], m.inputs[1]); t.l.new(e.outputs[0], m.inputs[2]); return t.out(m.outputs[0])
    return t.out(e.outputs[0])
def glow(name): return _emit(name, lambda t: t.mix(t.attr('tint'), (1., .33, .07), (1., .62, .24)), 5)
def lampglow(name): return _emit(name, (1., .55, .2), 9)
def fire(name): return _emit(name, lambda t: t.mix(t.attr('tint'), (1., .14, .015), (1., .60, .14)), 11)
def flake(name):
    t = T(name); e = t.new('ShaderNodeEmission'); e.inputs[0].default_value = (.86, .94, 1., 1); t.l.new(t.look('flakes'), e.inputs[1]); tr = t.new('ShaderNodeBsdfTransparent'); x = t.new('ShaderNodeMixShader'); lp = t.new('ShaderNodeLightPath')
    t.l.new(t.math('MULTIPLY', t.attr('tint'), lp.outputs['Is Camera Ray'], True), x.inputs[0]); t.l.new(tr.outputs[0], x.inputs[1]); t.l.new(e.outputs[0], x.inputs[2]); o = t.new('ShaderNodeOutputMaterial'); t.l.new(x.outputs[0], o.inputs[0]); return t.mat
def icicle(name):
    t = T(name); b = t.bsdf((.62, .76, .84), .15, .6); return t.out(b.outputs[0])
def hill(name):
    t = T(name); nz = t.new('ShaderNodeSeparateXYZ'); t.l.new(t.new('ShaderNodeNewGeometry').outputs['True Normal'], nz.inputs[0])
    k = t.math('ADD', nz.outputs[2], t.math('MULTIPLY', t.math('SUBTRACT', t.noise(.035, 4), .5), .55)); r = t.mix(t.step(t.noise(.02, 3), .4, .6), (.035, .042, .060), (.095, .095, .110))
    return t.out(t.bsdf(t.mix(t.step(k, .50, .58), r, (.74, .78, .84)), .95, .1).outputs[0])
def smoke(name):
    t = T(name); lw = t.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5
    f = t.math('POWER', t.math('SUBTRACT', 1, lw.outputs['Facing']), 2.4)
    f = t.math('MULTIPLY', f, t.attr('tint')); f = t.math('MULTIPLY', f, t.math('ADD', t.math('MULTIPLY', t.step(t.noise(1.1, 4, (.7, 1, 1.3), 'pos', 1.4), .36, .66), 1.15), .06))
    f = t.math('MULTIPLY', f, t.look('smoke_amount' if name == 'smoke' else 'veil_amount'))
    d = t.new('ShaderNodeEmission'); t.l.new(t.look('smoke_colour' if name == 'smoke' else 'veil_colour', 'Color'), d.inputs[0])
    lp = t.new('ShaderNodeLightPath'); f = t.math('MULTIPLY', f, lp.outputs['Is Camera Ray'])
    tr = t.new('ShaderNodeBsdfTransparent'); m = t.new('ShaderNodeMixShader'); t.l.new(f, m.inputs[0]); t.l.new(tr.outputs[0], m.inputs[1]); t.l.new(d.outputs[0], m.inputs[2])
    o = t.new('ShaderNodeOutputMaterial'); t.l.new(m.outputs[0], o.inputs[0]); return t.mat
