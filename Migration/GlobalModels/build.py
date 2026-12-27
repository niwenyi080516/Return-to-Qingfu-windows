"""Blender 5.3. Rebuild near meshes from the frozen, metre-scale campus GLBs."""
from zipfile import ZipFile
from pathlib import Path
import hashlib
import json
import math
import struct
import bpy
import bmesh
from mathutils import Vector as V

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'Saved/GlobalModels'
OUT.mkdir(exist_ok=True, parents=True)
UP = V((0, 0, 1))

report = {}


def bounds(bm):
    return [[func(v.co[i] for v in bm.verts) for i in range(3)] for func in (min, max)]


def polygon(bm, verts, slot, tint=None):
    f = bm.faces.new(verts)
    f.material_index = slot
    f.normal_update()
    origin = verts[0].co
    u = (verts[1].co - origin).normalized()
    v = f.normal.cross(u)
    uv = bm.loops.layers.uv.active
    for loop in f.loops:
        d = loop.vert.co - origin
        loop[uv].uv = (d.dot(u), d.dot(v))
        if tint:
            loop[bm.loops.layers.color.active] = tint
    assert f.calc_area() > 1e-10
    return f


def sweep(bm, a, b, cross, profile, slot, tint=None, taper=1):
    """Closed chamfered extrusion with face-aligned UVs. Profile is CCW along axis."""
    normal = (b - a).normalized().cross(cross)
    rings = [[bm.verts.new(p + (cross*x + normal*y)*k) for x, y in profile]
             for p, k in ((a, 1), (b, taper))]
    low, high = rings
    polygon(bm, low[::-1], slot, tint)
    polygon(bm, high, slot, tint)
    for i in range(len(low)):
        polygon(bm, [low[i-1], low[i], high[i], high[i-1]], slot, tint)


def round_profile(r, n):
    return [(r*math.cos(i*math.tau/n), r*math.sin(i*math.tau/n)) for i in range(n)]


def facade(bm, mats):
    if 'MI_QF_AnodisedFrame' not in mats:
        return 0
    frame = mats.index('MI_QF_AnodisedFrame')
    # Only original rectangular 36 mm sash bars, never the mitred perimeter or glazing.
    bars, remove = [], []
    for e in bm.edges:
        if not e.is_manifold or e.calc_length() < .3:
            continue
        a, b = e.link_faces
        if a.material_index != frame or b.material_index != frame:
            continue
        if not all(abs(min(edge.calc_length() for edge in f.edges) - .036) < .0001 for f in (a, b)):
            continue
        corners = sorted(set(a.verts) | set(b.verts), key=lambda v: v.index)
        if len(corners) != 4:
            continue
        center = sum((v.co for v in corners), V()) / 4
        long = max(a.edges, key=lambda edge: 0 if edge == e else edge.calc_length())
        axis = (long.verts[1].co - long.verts[0].co).normalized()
        half = axis * long.calc_length() * .5
        bars.append((center-half, center+half, a.normal.cross(axis), abs(axis.z) < .5))
        remove.extend([a, b])
    if not bars:
        return 0
    bmesh.ops.delete(bm, geom=remove, context='FACES')
    for a, b, cross, transom in bars:
        depth = .023 if transom else .011
        profile = [(-.018, -.019), (.018, -.019), (.018, depth-.005),
                   (.013, depth), (-.013, depth), (-.018, depth-.005)]
        sweep(bm, a, b, cross, profile, frame)
    return len(bars)


def roof(bm, mats):
    if 'MI_QF_RoofHem' not in mats:
        return 0
    slot = mats.index('MI_QF_RoofHem')
    # Return the exposed 32 mm fascia inward under the original eaves.
    groups = {}
    for f in bm.faces:
        if f.material_index != slot or abs(f.normal.z) > .01:
            continue
        n = f.normal
        normal = V((round(n.x), round(n.y), 0))
        side = UP.cross(normal)
        p = f.verts[0].co
        key = (*normal[:2], round(p.dot(normal), 4))
        groups.setdefault(key, []).extend([v.co.copy() for v in f.verts])
    for (nx, ny, offset), points in groups.items():
        normal = V((nx, ny, 0))
        side = UP.cross(normal)
        ref = normal * (offset-.002) + UP*min(p.z for p in points)
        a, b = (ref + side*fn(p.dot(side) for p in points) for fn in (min, max))
        sweep(bm, b, a, UP, [(0, .009), (.009, 0), (.028, 0), (.028, .008),
                             (.008, .019), (.008, .113), (0, .113)], slot)
    return len(groups)


def fixture(bm, name):
    if name == 'QFS_Curb':
        # A recessed expansion joint and a chamfer across both ends of the cap.
        for v in bm.verts:
            if abs(v.co.x) > .499 and v.co.z > .061:
                v.co.z -= .006
                v.co.y *= .97
        return 2
    if name == 'QFC_M0033':
        # Cast shadow reveals at the pillar head and plinth. Inside coping envelope.
        for z, r in ((.57, .249), (2.434, .255)):
            corners = [(-r+.009,-r),(r-.009,-r),(r,-r+.009),(r,r-.009),
                       (r-.009,r),(-r+.009,r),(-r,r-.009),(-r,-r+.009)]
            sweep(bm, V((-1.95,0,z)), V((-1.95,0,z+.022)), V((1,0,0)), corners, 3)
        return 2
    if name == 'QFC_M0034':
        for i in (-1, 1):
            for z in (.62, 2.03, 2.24):
                # Inset collar on each transverse rail.
                sweep(bm, V((i*1.634,0,z)), V((i*1.674,0,z)), V((0,1,0)),
                      [(-.034,-.031),(.034,-.031),(.034,.031),(-.034,.031)], 0)
        return 6
    if name == 'QFC_M0036':
        for y in (-.32, .32):
            for x in (-.61, -.305, 0, .305, .61):
                sweep(bm, V((x,y-.136,.235)), V((x,y+.136,.235)), V((1,0,0)),
                      [(-.006,-.005),(.006,-.005),(.006,.004),(-.006,.004)], 1)
        return 10
    if name.endswith('Drain'):
        width = {'QFS_RoadDrain':.61,'QFS_TrackDrain':.64,'QFS_CourtDrain':.82}[name]
        for s in (-1, 1):
            x = s * (width*.5 - .074)
            sweep(bm, V((-abs(x),s*.026,.005)), V((abs(x),s*.026,.005)), V((0,1,0)), round_profile(.004, 6), 1)
        return 2
    return 0


def tree(bm, name, box):
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.000001)
    if name.startswith('QF_Bole'):
        for v in bm.verts:
            z = v.co.z
            if .0001 < z < .9999:
                angle = math.atan2(v.co.y,v.co.x)
                amplitude = .046 if 'Bark' in name else .022
                ridge = amplitude*math.sin(17*angle+4*z)*math.sin(math.pi*z)
                for i in (0,1):
                    v.co[i] = max(box[0][i], min(box[1][i],v.co[i]*(1+ridge)))
        for f in bm.faces:
            f.smooth = abs(f.normal.z) < .95
        return 1
    if 'Bough' in name:
        hand = -1 if 'ForkL' in name else 1
        habit = int(name[-1])
        a, b = ((V((.27,-.11,.46)),V((.68,-.06,.75))) if 'Main' in name
                else (V((.57,-hand*.38,.69)), V((.78,-hand*.59,.89))))
        for j in range(2):
            root = a.lerp(b,.26+j*.4)
            end = root + V((.105, (.075 if j else -.082)*hand, .17-.02*habit))
            for i in range(3):
                end[i] = max(box[0][i]+.012,min(box[1][i]-.012,end[i]))
            sweep(bm,root,end,(end-root).cross(UP).normalized(),round_profile(.011 if 'Main' in name else .007,5),
                  0, (.408,.318,.226,1), .21)
        return 2
    # Form asymmetric leaf shoulders while preserving the authored folds, roots and tips.
    candidates = [e for e in bm.edges if e.is_boundary and all(len(v.link_faces)<=4 for v in e.verts)]
    chosen = [e for e in candidates if e.index%5==0]
    out = bmesh.ops.subdivide_edges(bm, edges=chosen, cuts=1, use_grid_fill=False)
    for v in out['geom_inner']:
        if isinstance(v,bmesh.types.BMVert):
            v.co.z = max(box[0][2], v.co.z - .0045)
    return len(chosen)



def run(source, category, placements):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source), merge_vertices=True)
    bpy.ops.object.select_all(action='DESELECT')
    targets = {}
    for obj in list(bpy.context.scene.objects):
        if obj.type != 'MESH':
            continue
        name = obj.name
        mesh = obj.data
        mats = [mat.name for mat in mesh.materials]
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.normal_update()
        before = bounds(bm)
        ntri = len(bm.faces)
        if category.startswith('Architecture/LOD0'):
            kind = 'sash' if 'MI_QF_AnodisedFrame' in mats else 'eaves'
            count = (facade if kind == 'sash' else roof)(bm,mats)
        elif category == 'Plants':
            kind = 'leaf' if 'Shrub' in name else ('twig' if 'Bough' in name else 'bark')
            count = tree(bm,name,before)
        else:
            kind = 'fittings'
            count = fixture(bm,name)
        if not count:
            bm.free()
            continue
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
        bm.normal_update()
        after = bounds(bm)
        delta = max(abs(a-b) for row1,row2 in zip(before,after) for a,b in zip(row1,row2))
        assert delta < .0002, (name,delta,before,after)
        assert len(bm.loops.layers.uv.keys()) >= 1
        if category == 'Plants':
            assert bm.loops.layers.color.active
        assert not any(v for v in bm.verts if not v.link_faces)
        assert not any(f.calc_area() < 1e-12 for f in bm.faces), name
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        assert not mesh.validate(clean_customdata=False)
        obj.select_set(True)
        report[name] = targets[name] = dict(source=source.relative_to(M).as_posix(),
            asset=f'/Game/Qingfu/Blender/{category}/{source.stem}/{source.stem}/StaticMeshes/{name}',
            kind=kind, elements=count, placements=placements[name], triangles=[ntri,len(mesh.polygons)],
            bounds=after, slots=mats, pack=source.stem+'.glb')
        print('REBUILT', name, count, ntri, len(mesh.polygons), flush=True)
    assert targets
    file = OUT / (source.stem+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(file),export_format='GLB',use_selection=True,
        export_yup=True, export_normals=True, export_texcoords=True, export_vertex_color='ACTIVE',
        export_image_format='NONE', export_animations=False)
    glb = file.read_bytes()
    data = json.loads(glb[20:20+struct.unpack_from('<I',glb,12)[0]])
    assert set(m['name'] for m in data['meshes']) == set(targets)
    for obj in data['meshes']:
        row = targets[obj['name']]
        row['sha256'] = hashlib.sha256(glb).hexdigest()
        assert [data['materials'][p['material']]['name'] for p in obj['primitives']] == row['slots']
        for p in obj['primitives']:
            assert {'POSITION','NORMAL','TEXCOORD_0'} <= set(p['attributes'])
            if category == 'Plants':
                assert 'COLOR_0' in p['attributes']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(file))
    for name, row in targets.items():
        mesh = bpy.data.objects[name].data
        assert len(mesh.polygons) == row['triangles'][1] and mesh.uv_layers.active
        if category == 'Plants':
            assert mesh.color_attributes.active_color



M = OUT/'source'
categories = {'BolesR3':'Plants', 'HedgesR4':'Plants', 'SiteworksR1':'Siteworks',
              'FixturesR3':'Architecture/Fixtures0', 'ArchitectureA':'Architecture/LOD0'}
with ZipFile(HERE/'source.zip') as source:
    counts = json.loads(source.read('counts.json'))
    for item in source.namelist():
        if item.endswith('.glb'):
            path = Path(source.extract(item,M))
            run(path,categories[item.split('/')[0]],counts)
assert set(report)==set(counts)
(OUT/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print('VALIDATED',len(report),sum(r['placements'] for r in report.values()))

