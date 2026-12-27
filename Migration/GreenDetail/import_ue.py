"""Import only the additional meshes. Never open or re-save the campus map."""
import os, unreal as u, json, hashlib
from pathlib import Path
project=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
root=Path(os.environ.get('QFROOT',project))
d=root/'Saved/GreenDetail'
here=Path(__file__).resolve().parent
rows=json.loads((d/'manifest.json').read_text())
base='/Game/Qingfu/GreenDetail'
A=u.EditorAssetLibrary
T=u.AssetToolsHelpers.get_asset_tools()
E=u.MaterialEditingLibrary
P=u.MaterialProperty
MS=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
def put(o,**kw):
    for k,v in kw.items():o.set_editor_property(k,v)
    return o
def imp(path,cls):
    task=put(u.AssetImportTask(),filename=str(path),destination_path=base+'/Import',automated=True,save=False,replace_existing=True)
    T.import_asset_tasks([task])
    objs=[o for o in task.get_objects() if isinstance(o,cls)]
    assert len(objs)==1,(path,objs)
    return objs[0]
def need(ok):
    if not ok:raise RuntimeError('material connection or save failed')
def node(m,kind,x,y,**kw):
    return put(E.create_material_expression(m,getattr(u,'MaterialExpression'+kind),x,y),**kw)
def wire(a,b,pin,out=''):
    need(E.connect_material_expressions(a,out,b,pin))
def link(a,p,out=''):need(E.connect_material_property(a,out,p))
def custom(m,code,items,y):
    inputs=[put(u.CustomInput(),input_name=k) for k,src,out in items]
    fx=node(m,'Custom',-455,y,code=code,inputs=inputs,output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)
    for k,src,out in items:wire(src,fx,k,out)
    return fx
def material(name,texture=None):
    path=base+'/'+name
    m=u.load_asset(path) if A.does_asset_exist(path) else T.create_asset(name,base,u.Material,u.MaterialFactoryNew())
    E.delete_all_material_expressions(m)
    put(m,two_sided=True)
    vc=node(m,'VertexColor',-1130,-100)
    if texture:
        put(m,blend_mode=u.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.39,shading_model=u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
        sm=node(m,'TextureSample',-1100,140,texture=texture)
        color=node(m,'Multiply',-790,90)
        wire(vc,color,'A','');wire(sm,color,'B','')
        fade=node(m,'PerInstanceFadeAmount',-1070,490)
        coverage=node(m,'Multiply',-770,475)
        wire(fade,coverage,'A');wire(sm,coverage,'B','A')
        link(coverage,P.MP_OPACITY_MASK)
        link(color,P.MP_BASE_COLOR)
        transmission=node(m,'Multiply',-480,215,const_b=.46)
        wire(color,transmission,'A');link(transmission,P.MP_SUBSURFACE_COLOR)
    elif name=='M_GD_Turf':
        wp=node(m,'WorldPosition',-1240,200)
        eye=node(m,'CameraPositionWS',-1240,470)
        paint=custom(m,(here/'turf.hlsl').read_text(encoding='utf8'),[('PosCm',wp,''),('Pigment',vc,'')],-230)
        link(paint,P.MP_BASE_COLOR)
        # A grass canopy scatters light upwards on both faces. Prevent
        # thin back-facing blades going black in grazing daylight.
        put(m,tangent_space_normal=False)
        up=node(m,'Constant3Vector',-870,800,constant=u.LinearColor(0,0,1,1))
        link(up,P.MP_NORMAL)
        clock=node(m,'Time',-1240,690)
        fade=custom(m,(here/'sway.hlsl').read_text(encoding='utf8'),
                    [('PosCm',wp,''),('EyeCm',eye,''),('TSeconds',clock,'')],440)
        link(fade,P.MP_WORLD_POSITION_OFFSET)
    else:link(vc,P.MP_BASE_COLOR,'')
    link(node(m,'Constant',-255,80,r=.88),P.MP_ROUGHNESS)
    link(node(m,'Constant',-255,-45,r=.11),P.MP_SPECULAR)
    E.set_material_usage(m,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    E.recompile_material(m)
    need(A.save_loaded_asset(m,False))
    return m
def matname(n):return 'M_GD_Privet' if 'Shrub' in n else ('M_GD_Turf' if 'Turf' in n else 'M_GD_Pigment')
def verify(mesh,n):
    b=mesh.get_bounds();ext=b.box_extent
    expected=[(h-l)*50 for l,h in zip(*rows[n]['bounds'])]
    got=[ext.x,ext.y,ext.z]
    assert max(abs(a-b) for a,b in zip(expected,got))<.15,(n,expected,got)
    assert mesh.get_num_sections(0)==1 and MS.get_num_uv_channels(mesh,0)>0
    assert mesh.get_material(0).get_name()==matname(n)
    assert abs(mesh.get_num_triangles(0)-rows[n]['tris'])<=max(1,rows[n]['tris']*.005),n
    return dict(asset=mesh.get_path_name(),tris=mesh.get_num_triangles(0),halfExtentCm=got,material=matname(n))
result={}
if os.environ.get('QF_VERIFY')=='1':
    prev=json.loads((d/'import.json').read_text())
    for n,row in prev.items():
        result[n]=verify(u.load_asset(row['asset']),n)
    assert prev==result and set(prev)==set(rows)
    (d/'readback.json').write_text(json.dumps(result,indent=2))
else:
    texture=imp(d/'T_Privet.png',u.Texture2D)
    put(texture,srgb=True,never_stream=False)
    need(A.save_loaded_asset(texture,False))
    mats={k:material(k,texture if k=='M_GD_Privet' else None) for k in sorted(set(map(matname,rows)))}
    for n,info in rows.items():
        path=d/(n+'.glb')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==info['sha256']
        mesh=imp(path,u.StaticMesh)
        settings=mesh.get_editor_property('nanite_settings')
        if settings.get_editor_property('enabled'):
            MS.set_nanite_settings(mesh,put(settings,enabled=False),True)
        MS.remove_collisions(mesh)
        mesh.set_material(0,mats[matname(n)])
        result[n]=verify(mesh,n)
        need(A.save_loaded_asset(mesh,False))
        u.log('QF_IMPORT '+str(result[n]))
    (d/'import.json').write_text(json.dumps(result,indent=2))
u.log('QF_OK '+str(len(result)))
