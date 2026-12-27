"""Unreal 5.9 Python commandlet. Import in memory and update only LOD0."""
from pathlib import Path
import hashlib
import json
import os
import unreal as u

ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
D = ROOT/'Saved/GlobalModels'
rows = json.loads((D/'manifest.json').read_text(encoding='utf8'))
ms = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
lib = u.EditorAssetLibrary
at = u.AssetToolsHelpers.get_asset_tools()


def signature(sm):
    count = ms.get_lod_count(sm)
    assert count >= 2
    slots = sm.get_editor_property('static_materials')
    return dict(slots=[[str(slot.get_editor_property('material_slot_name')),
                        sm.get_material(i).get_path_name()] for i,slot in enumerate(slots)],
                sections=[[ms.get_lod_material_slot(sm,i,s) for s in range(sm.get_num_sections(i))]
                          for i in range(count)],
                screens=list(ms.get_lod_screen_sizes(sm)),
                far=[sm.get_num_triangles(i) for i in range(1,count)],
                collision=[ms.get_simple_collision_count(sm), ms.get_convex_collision_count(sm)],
                nanite=sm.get_editor_property('nanite_settings').get_editor_property('enabled'))


def extents(sm):
    b = sm.get_bounds()
    return [getattr(x,axis) for x in [b.origin,b.box_extent] for axis in 'xyz']


def stage(pack, sha):
    file = D/pack
    assert hashlib.sha256(file.read_bytes()).hexdigest() == sha
    task = u.AssetImportTask()
    for k,v in dict(filename=str(file), destination_path='/Game/QFTransientModels/'+file.stem,
                    automated=True, save=False, replace_existing=False).items():
        task.set_editor_property(k,v)
    at.import_asset_tasks([task])
    objects = [o for o in task.get_objects() if isinstance(o,u.StaticMesh)]
    result = {sm.get_name():sm for sm in objects}
    assert set(result) == {n for n,r in rows.items() if r['pack']==pack}, (pack,list(result))
    return result


def apply_all():
    staged, dest, check = {}, {}, {}
    assert not (ROOT/'Content/QFTransientModels').exists()
    for name,r in rows.items():
        if name not in staged:
            staged.update(stage(r['pack'],r['sha256']))
        src = staged[name]
        sm = dest[name] = u.load_asset(r['asset'])
        assert sm and sm.get_name()==name
        settings = src.get_editor_property('nanite_settings')
        if settings.get_editor_property('enabled'):
            settings.set_editor_property('enabled',False)
            ms.set_nanite_settings(src,settings,True)
        before = signature(sm)
        assert max(abs(a-b) for a,b in zip(extents(src),extents(sm))) < .05, (name,extents(src),extents(sm))
        assert src.get_num_sections(0)==sm.get_num_sections(0), name
        assert ms.get_num_uv_channels(src,0)>0
        near = src.get_num_triangles(0)
        assert abs(near-r['triangles'][1]) <= max(1,near*.003), (name,near,r['triangles'])
        for i,slot in enumerate(src.get_editor_property('static_materials')):
            key = str(slot.get_editor_property('material_slot_name'))
            assert before['slots'][i][0] == key, (name,i,key,before['slots'])
            src.set_material(i,sm.get_material(i))
        assert signature_slots(src) == before['sections'][0], (name,signature_slots(src),before['sections'][0])
        sm.modify()
        assert ms.set_lod_from_static_mesh(sm,0,src,0,True)==0, name
        for idx,original in enumerate(before['sections'][0]):
            if ms.get_lod_material_slot(sm,0,idx)!=original:
                ms.set_lod_material_slot(sm,original,0,idx)
        after = signature(sm)
        assert after==before,(name,before,after)
        assert sm.get_num_triangles(0)==near, name
        check[name]=dict(signature=after,near=near,bounds=extents(sm))
        u.log('QF_MODEL_READY '+name)
    for sm in dest.values():
        assert lib.save_loaded_asset(sm,False)
    (D/'ue.json').write_text(json.dumps(check,indent=2),encoding='utf8')
    u.log('QF_MODEL_SAVED '+str(len(dest)))


def signature_slots(sm):
    return [ms.get_lod_material_slot(sm,0,s) for s in range(sm.get_num_sections(0))]


def verify_all():
    check=json.loads((D/'ue.json').read_text(encoding='utf8'))
    assert set(check)==set(rows)
    for name,r in rows.items():
        sm=u.load_asset(r['asset'])
        assert signature(sm)==check[name]['signature'],name
        assert sm.get_num_triangles(0)==check[name]['near'],name
        assert ms.get_num_uv_channels(sm,0)>0
        assert extents(sm)==check[name]['bounds'],name
    u.log('QF_MODEL_VERIFIED '+str(len(rows)))


if os.environ.get('QF_MODELS_VERIFY') == '1':
    verify_all()
else:
    apply_all()


