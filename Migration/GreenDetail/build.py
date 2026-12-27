"""Blender 5.3. Local additive details, in the existing UE component's local metres."""
import bpy, json, os, random, math, zipfile, struct, hashlib
from pathlib import Path
from mathutils import Vector as V
from math import pi, sin, cos, tau, sqrt
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WEB=Path(os.environ['QFWEB'])
OUT=ROOT/'Saved/GreenDetail'
OUT.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def collection(name):
    c=bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c
library=collection('01 • New near meshes | metres')
bases=collection('02 • Windows anchors | hidden reference')
study=collection('03 • Review garden')
up=V((0,0,1))
def move(o,c):
    for group in list(o.users_collection):group.objects.unlink(o)
    c.objects.link(o)
def tint(col,f):return tuple(min(1.,max(0.,v*f)) for v in col)
def rng(k):return random.Random(517+k)
def material(name):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value=.84
    vc=mat.node_tree.nodes.new('ShaderNodeVertexColor')
    vc.layer_name='Color'; vc.location=(-330,200)
    mat.node_tree.links.new(vc.outputs['Color'], shader.inputs['Base Color'])
    return mat
plain=material('Plant pigment')
orig=material('Base • approximate pigment')
leaf=material('Privet • scanned pigment')
turf=material('Turf • blade')
# Source leaf windows and their true alpha silhouettes from web v1.22.
atlas=bpy.data.images.load(str(WEB/'assets/privet.webp'))
assert atlas.size[0] and atlas.pixels[0]>=0
atlas.file_format='PNG';atlas.save(filepath=str(OUT/'T_Privet.png'));atlas.filepath_raw=str(OUT/'T_Privet.png');atlas.pack()
graph=leaf.node_tree
tex=graph.nodes.new('ShaderNodeTexImage');tex.image=atlas;tex.location=(-650,-20)
mix=graph.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.location=(-235,220)
vc=next(x for x in graph.nodes if x.type=='VERTEX_COLOR');vc.location=(-650,250)
shader=graph.nodes.get('Principled BSDF')
for a,b in [(tex.outputs[0],mix.inputs[1]),(vc.outputs[0],mix.inputs[2]),(mix.outputs[0],shader.inputs['Base Color']),(tex.outputs[1],shader.inputs['Alpha'])]:graph.links.new(a,b)
rects=[(.04,.080,.25,.34),(.456,.033,.63,.40),(.225,.634,.348,.93),(.366,.687,.498,.92),(.536,.664,.65,.90),(.58,.376,.702,.59)]
source={}
with zipfile.ZipFile(HERE.parent/'GlobalModels/source.zip') as archive:
    counts=json.loads(archive.read('counts.json'))
    for n in archive.namelist():
        if not ('Bole_' in n or 'Shrub_' in n):continue
        f=OUT/Path(n).name;f.write_bytes(archive.read(n))
        bpy.ops.import_scene.gltf(filepath=str(f))
        o=bpy.data.objects[f.stem];move(o,bases);source[f.stem]=o
        o.data.materials.clear();o.data.materials.append(orig)
        o.data.color_attributes.active_color.name='Color'
bpy.ops.import_scene.gltf(filepath=str(WEB/'assets/planting.glb'))
for o in list(bpy.context.selected_objects):
    if o.name.startswith('Flower'):
        source[o.name]=o;move(o,bases)
        o.data.materials.clear();o.data.materials.append(orig);o.data.color_attributes.active_color.name='Color'
    else:bpy.data.objects.remove(o,do_unlink=True)
assets={}
class Shape:
    def __init__(self):self.v=[];self.f=[];self.col=[];self.uv=[]
    def point(self,p,c,uv=(.5,.5)):
        self.v.append(tuple(p));self.col.append((*c,1));self.uv.append(uv)
        return len(self.v)-1
    def strip(self,a,b,close=False):
        for i in range(len(a) if close else len(a)-1):
            j=(i+1)%len(a)
            self.f.extend([(a[i],a[j],b[j]),(b[j],b[i],a[i])])
    def finish(self,name,mat,smooth=False):
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.v,[],self.f);mesh.update()
        assert not mesh.validate() and min(p.area for p in mesh.polygons)>1.e-10
        color=mesh.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='POINT')
        color.data.foreach_set('color',[v for col in self.col for v in col])
        mesh.color_attributes.active_color=color
        uv=mesh.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv',[v for loop in mesh.loops for v in self.uv[loop.vertex_index]])
        if smooth:
            for f in mesh.polygons:f.use_smooth=True
        mesh.materials.append(mat)
        o=bpy.data.objects.new(name,mesh);library.objects.link(o);assets[name]=o
        return o

def hedge(index,anchor):
    r=rng(index);m=Shape()
    # Select the outer actual Windows twigs in a polar grid. Keep attachment
    # points well inside the existing crown rather than scattering floating cards.
    sites={}
    for v in anchor.data.vertices:
        p=v.co.copy()
        if p.z<-.16 or p.length<.51:continue
        k=(int((math.atan2(p.y,p.x)+pi)*23/tau),int((p.z+.16)*6))
        if k not in sites or sites[k].length<p.length:sites[k]=p
    # Place additional buds across the exposed low-poly core, between the
    # wood tips. Raycast the largest faces only, ignoring the thin leaf tips.
    from mathutils.bvhtree import BVHTree
    core=BVHTree.FromPolygons([v.co for v in anchor.data.vertices],
        [list(f.vertices) for f in anchor.data.polygons if f.area>.007])
    for j in range(166):
        h=(j+.5)/166*1.56-.56; az=j*2.39996
        ray=V((cos(az)*sqrt(1-h*h),sin(az)*sqrt(1-h*h),h))
        hit=core.ray_cast(ray*2,-ray,1.64)[0]
        if hit is not None:sites[('core',j)]=hit+ray*.025
    for key,bud in sites.items():
        n=(bud+up*.075).normalized();d=n.cross(up).normalized();v=d.cross(n).normalized()
        root=bud*(.91 if key[0]=="core" else .76)
        tip=bud+n*r.uniform(.019,.061)
        for tangent in [d,v]:
            m.strip(*[[m.point(p+tangent*w*s,(.57,.43,.29),(.866+s*.013,y)) for s in (-1,1)] for p,w,y in [(root,.009,.18),(tip,.002,.79)]])
        turn=r.random()*tau
        for k in range(5):
            theta=turn+k*2.4
            along=d*cos(theta)+v*sin(theta);side=n.cross(along)
            origin=root.lerp(tip,.54+.108*k)
            length=r.uniform(.161,.247)*(1.0 if k!=4 else .8)
            width=length*r.uniform(.225,.282)
            a,b,c,e=r.choice(rects)
            value=r.uniform(.84,1.17)*(.83+bud.z*.34)
            hue=(.67,.93,.78) if k<4 else (.95,.98,.64)
            prev=None
            for t in (0,.48,1):
                mid=origin+along*(length*t)+n*(length*(t*(.42+.09*k)+.7*t*(1-t)))+up*.021*t
                row=[m.point(mid+side*width*s-n*.012*abs(s),tint(hue,value*(.5+.55*t)*(1.09 if s==0 else .95)),(a+(c-a)*(s+1)*.5,1-e+(e-b)*t)) for s in (-1,0,1)]
                if prev:m.strip(prev,row)
                prev=row
    m.finish('GD_'+anchor.name[3:],leaf,True)

def bole(anchor,washed):
    # Read each ring directly from the Windows trunk. Deliberately leave the
    # joins bare. Broken strips make relief, with the original bark in between.
    m=Shape();r=rng(50+washed)
    bands={}
    for v in anchor.data.vertices:
        x,y,z=v.co
        bands.setdefault(round(z,4),set()).add((round(x,5),round(y,5)))
    rings=[]
    for z,coords in sorted(bands.items()):
        cx,cy=(sum(axis)/len(coords) for axis in zip(*coords))
        if len(coords)==57:coords.remove(min(coords,key=lambda xy:(xy[0]-cx)**2+(xy[1]-cy)**2))
        ring=sorted(coords,key=lambda xy:math.atan2(xy[1]-cy,xy[0]-cx)%tau)
        assert len(ring)==56,(z,len(ring))
        rings.append([V((*p,z)) for p in ring])
    for j in range(48):
        col=r.choice([(.49,.45,.37),(.62,.60,.53),(.38,.37,.33)]) if washed else r.choice([(.095,.045,.022),(.19,.098,.046),(.14,.075,.034),(.065,.038,.023)])
        angle=(j+r.uniform(.1,.9))*tau/48
        first=r.choice([0,0,0,1,2,3]);last=r.randrange(max(5,first+3),len(rings)+1)
        width=r.uniform(.024,.052)
        prev=None
        for i in range(first,last):
            ring=rings[i];z=ring[0].z
            ang=angle+.021*sin(2*j+z*7)
            def surface(a):
                a%=tau
                center=sum(ring,V())/len(ring)
                ahead=[(math.atan2(p.y-center.y,p.x-center.x)-a)%tau for p in ring]
                k=ahead.index(min(ahead))
                lo=(a-math.atan2(ring[k-1].y-center.y,ring[k-1].x-center.x))%tau
                p=ring[k-1].lerp(ring[k],lo/(lo+ahead[k]+1e-12))
                return p
            amp=.022 if washed else .046
            row=[]
            for s in (-1,0,1):
                t=ang+width*s
                p=surface(t)
                f=amp*sin(17*t+4*z)*sin(pi*z)
                f+=(-.015 if i in (first,last-1) else (.024 if not s else -.018))
                p.x*=1+f;p.y*=1+f
                row.append(m.point(p,tint(col,(.82,1.18,.68)[s+1]*(.67+.33*min(z*5,1))),((s+1)*.5,z)))
            if prev:m.strip(prev,row)
            prev=row
    m.finish('GD_'+anchor.name[3:],plain,True)

def flower():
    # Borrow the web plant's actual basal fan, then grow a smaller secondary
    # bloom on an inclined stem. The original flower remains in place in UE.
    m=Shape();o=source['Flower0'];r=rng(46)
    for f in o.data.polygons:
        pts=[o.data.vertices[i].co for i in f.vertices]
        if max(p.z for p in pts)>.23:continue
        m.f.append(tuple(m.point(V((-p.y*.83,p.x*.83,p.z*.78)),tuple(o.data.color_attributes.active_color.data[li].color)[:3]) for p,li in zip(pts,f.loop_indices)))
    head=V((-.105,.037,.257));prev=None
    for t in (0,.4,.72,1):
        row=[m.point(head*t+V((.014*sin(t*pi),0,0))+.0025*V((cos(a*tau/5),sin(a*tau/5),0)),(.051,.195,.026)) for a in range(5)]
        if prev:m.strip(prev,row,True)
        prev=row
    for k in range(24):
        a=k*2.39996;axis=V((cos(a),sin(a),.12))
        side=up.cross(axis);l=r.uniform(.033,.048)*(1 if k<13 else .68)
        prev=None
        for t in (0,.48,.88,1):
            row=[m.point(head+axis*(l*t)+side*(s*(.002+.011*sin(2.76*t)))+up*((.005 if k<13 else .014)*t+.009*t*t+.003*abs(s)),(1.,.27+.58*t,.018+.19*t),(.5+.5*s,t)) for s in (-1,0,1)]
            if prev:m.strip(prev,row)
            prev=row
    for j in range(46):
        a=j*2.4;d=.012*sqrt(j/46);p=head+V((cos(a)*d,sin(a)*d,.011-d*.35))
        ring=[m.point(p+V((cos(t*pi/2),sin(t*pi/2),0))*.002,(.68,.18,.01)) for t in range(4)]
        mid=m.point(p+up*.004,(1,.67,.025))
        for i in range(4):m.f.append((ring[i-1],ring[i],mid))
    m.finish('GD_Bloom',plain,True)

def blades():
    r=rng(8675);m=Shape()
    # Stratified crowns plus a smaller peripheral shoot. No extra draw calls.
    side=36
    for i in range(side):
        for j in range(side):
            seed=V(((i+r.random())/side-.5,(j+r.random())/side-.5,-.0025))
            a=r.random()*tau
            for k in range(4):
                a+=2.4
                radial=V((cos(a),sin(a),0))
                root=seed+radial*(.010 if k==3 else r.uniform(.0,.003))
                lean=radial*r.uniform(.005,.017)
                w=V((-sin(a),cos(a),0))*r.uniform(.00135,.00248)
                h=r.uniform(.013,.035)*(.74 if k==3 else 1.)
                b=r.uniform(.71,1.06)*(.94+.06*sin(seed.x*24+sin(seed.y*47)))
                p0=m.point(root-w,tint((.37,.42,.27),b),(0,0))
                p1=m.point(root+w,tint((.37,.42,.27),b),(1,0))
                tip=m.point(root+lean+up*h,tint((.95,.94,.87),b),(.5,1))
                if k==0:
                    mid=root+lean*.28+up*h*.59
                    lo=m.point(mid-w*.72,tint((.68,.83,.49),b),(0,.59))
                    hi=m.point(mid+w*.72,tint((.68,.83,.49),b),(1,.59))
                    m.strip([p0,p1],[lo,hi]);p0,p1=lo,hi
                m.f.append((p0,p1,tip))
    m.finish('GD_Turf',turf)
for index,(key,obj) in enumerate(source.items()):
    if key.startswith('QF_Shrub'):hedge(index,obj)
    if key.startswith('QF_Bole'):bole(obj,'Washed' in key)
flower();blades()
def active(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True);bpy.context.view_layer.objects.active=o
rows={}
for name,o in assets.items():
    active(o);path=OUT/(name+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_yup=True,export_normals=True,export_texcoords=True,export_vertex_color='ACTIVE',export_materials='NONE',export_animations=False)
    buf=path.read_bytes();data=json.loads(buf[20:20+struct.unpack_from('<I',buf,12)[0]])
    prim=data['meshes'][0]['primitives'][0];assert set(['COLOR_0','POSITION','NORMAL','TEXCOORD_0'])<=prim['attributes'].keys()
    rows[name]=dict(tris=len(o.data.polygons),bounds=[list(o.bound_box[i]) for i in (0,6)],sha256=hashlib.sha256(buf).hexdigest())
    print(name,rows[name]['tris'])
(OUT/'manifest.json').write_text(json.dumps(rows,indent=2))
print('MESHES_OK',len(rows))
exec((HERE/'review.py').read_text(encoding='utf8'))
