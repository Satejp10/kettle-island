"""Step 1: runs the Blender scene script and keeps its shapes as plain number tables (geom.pkl)."""
import sys, os, runpy, pickle, json, time
from paths import BLENDER as S, work
import numpy as np
t0 = time.time()
sys.argv = [S + '/scene.py', work('scene.blend')]
g = runpy.run_path(S + '/scene.py', run_name='__main__')
import bpy
def arr(o):
    me = o.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(float)
    M = np.array(o.matrix_world); v = v @ M[:3, :3].T + M[:3, 3]
    m = len(me.polygons); ls = np.empty(m, np.int32); lt = np.empty(m, np.int32); mi = np.empty(m, np.int32); sm = np.empty(m, bool)
    me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt); me.polygons.foreach_get('material_index', mi); me.polygons.foreach_get('use_smooth', sm)
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
    at = {}
    for a in me.attributes:
        if a.data_type == 'FLOAT' and a.name in ('tint', 'dust', 'worn', 'prints', 'rock'): q = np.empty(len(a.data), np.float32); a.data.foreach_get('value', q); at[a.name] = (a.domain, q)
    flip = np.linalg.det(M[:3, :3]) < 0
    return dict(name=o.name, data=me.name, v=v.astype(np.float32), ls=ls, lt=lt, li=li, mi=mi, sm=sm, mats=[x.name for x in me.materials], at=at, flip=flip, M=M, coll=o.users_collection[0].name)
objs = []; inst = {}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    c = o.users_collection[0].name; dn = o.data.name
    if c in ('Trees', 'Undergrowth') or (c == 'Far' and dn.startswith('spruce')): inst.setdefault(dn, []).append((c, np.array(o.matrix_world)))
    elif o.name in ('snow_ground', 'ice'): continue
    else: objs.append(arr(o))
fields = {k: np.asarray(g[k], np.float32) for k in ('S', 'H', 'LD', 'PD', 'worn', 'steep')}
out = dict(objs=objs, inst=inst, fields=fields, box=(g['X0'], g['Y0'], g['X1'], g['Y1'], g['R0']), stamps=np.array(g['ST_']), paths=g['PATHS'], steps=g['STEPS'], ways=g['ways'], lights=g['LIGHTS'], TR=g['TR'], SPH=g['SPH'], HAB=g['HAB'],
           kind={o.name: (n, k) for n, l in g['GROUPS'].items() for o, k in l}, CAB=g['CAB'])
pickle.dump(out, open(work('geom.pkl'), 'wb'), 4)
print('kept', len(objs), 'objects', {k: len(v) for k, v in inst.items()}, round(time.time() - t0, 1), 's')
