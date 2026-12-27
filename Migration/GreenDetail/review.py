"""Run by build.py. A repeatable small planting study, not an in-game capture."""
library.hide_render=bases.hide_render=True
library.hide_viewport=bases.hide_viewport=True
def copyobj(o,loc,size=(1,1,1),yaw=0):
    p=bpy.data.objects.new('Study · '+o.name,o.data);study.objects.link(p)
    p.location=loc;p.scale=size;p.rotation_euler.z=yaw
    return p
def flat(name,col):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*col,1);bs.inputs['Roughness'].default_value=.85
    return m
def box(name,loc,size,m,bevel=.008):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.name=name;o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(m);move(o,study)
    if bevel:
        b=o.modifiers.new('Rounded arris','BEVEL');b.width=bevel;b.segments=3
    return o
soil=flat('Mulch',(.043,.034,.017));limestone=flat('Stone',(.49,.425,.304));brick=flat('Earth',(.27,.18,.09))
basegrass=flat('Stripe',(.045,.15,.032));line=flat('Mark',(.8,.82,.75))
box('Mulch',(0,.41,-.102),(18,3,.20),soil)
box('Walk',(0,-2.93,-.13),(18,4,.25),limestone)
for i in range(-9,9):box('Kerb',(i*.74,-1,.012),(.735,.16,.14),limestone)
for i in range(-4,6):box('Wall',(i*1.26,2.7,1),(1.25,.2,2.3),limestone if i%3 else brick)
layers=[]
def plant(key,p,sc,a):
    copyobj(source[key],p,sc,a)
    name='GD_Bloom' if key.startswith('Flower') else 'GD_'+key[3:]
    layers.append(copyobj(assets[name],p,sc,a))
r=rng(303)
for k in range(-3,4):
    variant=['Clipped0','Loose1','Clipped1','Loose0'][k%4]
    plant('QF_Shrub_'+variant,(k*1.17,.22+.18*sin(k*4),.32 if 'Clipped' in variant else .2),(.66,.67,.56),k*1.39)
for k in range(-14,14):
    s=r.uniform(.59,.96)
    plant('Flower'+str(k%4),(.21*k,r.uniform(-.79,-.54),0),(s,s,s),r.random()*tau)
for k in [-2.9,-.69,1.87,4.1]:
    plant('QF_Bole_Washed',(k,.83,0),(.205,.205,1.07),.3)
    plant('QF_Bole_Bark',(k,.83,1.07),(.205,.205,3.42),.3)
    bpy.ops.mesh.primitive_cylinder_add(vertices=56,radius=.196,depth=.096,location=(k,.83,1.07))
    o=bpy.context.object;o.data.materials.append(flat('Band',(.26,.022,.01)));move(o,study)
box('Ground',(0,-10,-.055),(16,8,.11),basegrass,0)
box('Paint',(0,-10,.0003),(16,.126,.0005),line,0)
for i in range(-3,4):
    for j in range(-2,3):layers.append(copyobj(assets['GD_Turf'],(i,j-10,0),yaw=r.randrange(4)*pi/2))
# A straight mid-line preview. In UE the shader handles the boxes, arcs and both pitches.
tree=turf.node_tree
def mathnode(typ,x,y):
    t=tree.nodes.new('ShaderNodeMath');t.operation=typ
    for k,val in enumerate([x,y]):
        if isinstance(val,(float,int)):t.inputs[k].default_value=val
        else:tree.links.new(val,t.inputs[k])
    return t.outputs[0]
p=tree.nodes.new('ShaderNodeNewGeometry')
s=tree.nodes.new('ShaderNodeSeparateXYZ');tree.links.new(p.outputs[0],s.inputs[0])
mask=mathnode('LESS_THAN',mathnode('ABSOLUTE',mathnode('ADD',s.outputs[1],10),0),.063)
tone=tree.nodes.new('ShaderNodeMixRGB');tone.inputs[1].default_value=(.044,.25,.035,1);tone.inputs[2].default_value=(.82,.86,.8,1);tree.links.new(mask,tone.inputs[0])
mult=tree.nodes.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY';mult.inputs[0].default_value=1
tree.links.new(tone.outputs[0],mult.inputs[1]);tree.links.new(next(n for n in tree.nodes if n.type=='VERTEX_COLOR').outputs[0],mult.inputs[2])
tree.links.new(mult.outputs[0],tree.nodes.get('Principled BSDF').inputs[0])
sun=bpy.data.lights.new('Late morning','SUN');sun.energy=3.65;sun.angle=.12;sun.color=(1,.87,.71)
light=bpy.data.objects.new(sun.name,sun);study.objects.link(light);light.rotation_euler=(.60,-.56,-.22)
scene.world=bpy.data.worlds.new('Courtyard daylight');scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.49,.66,.89,1);bg.inputs[1].default_value=.76
def camera(key,p,target,lens):
    c=bpy.data.cameras.new(key);o=bpy.data.objects.new(key,c);study.objects.link(o);o.location=p
    o.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler()
    c.lens=lens;c.clip_start=.018;c.dof.focus_distance=(V(p)-V(target)).length;c.dof.use_dof=True;c.dof.aperture_fstop=8
    return o
views=[camera('Garden',(1.66,-2.72,1.04),(-.09,.04,.48),50),
       camera('Leaf',(.58,-1.21,.73),(.09,-.26,.535),58),
       camera('Touchline',(.71,-10.77,.144),(.12,-10,.018),58),
       camera('Bark',(-.12,-.73,1.31),(-.71,.84,1.39),52)]
scene.camera=views[0];scene.render.engine='CYCLES';scene.cycles.samples=10;scene.cycles.max_bounces=4;scene.cycles.use_denoising=True
scene.render.resolution_x=1120;scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.46
bpy.ops.object.select_all(action='DESELECT')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Qingfu_GreenDetail.blend'),compress=True)
for view in views:
    scene.camera=view
    for enabled in ([False,True] if view.name=='Garden' else [True]):
        for obj in layers:obj.hide_render=not enabled
        scene.render.filepath=str(OUT/(view.name+('' if enabled else '_base')+'.png'))
        bpy.ops.render.render(write_still=True)
for n,row in rows.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(OUT/(n+'.glb')))
    m=bpy.data.objects[n]
    assert m.data.color_attributes.active_color and m.data.uv_layers.active
    assert len(m.data.polygons)==row['tris'] and not m.data.validate()
    for k,i in enumerate([0,6]):assert (V(m.bound_box[i])-V(row['bounds'][k])).length<.0001
print('FRESH_IMPORT_OK',len(rows))
