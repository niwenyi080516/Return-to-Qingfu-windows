from pathlib import Path
import unreal as u,collections,csv,json,re,sys,traceback
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration';T='/Game/Qingfu/Maps/CampusDesktop_Blender_Final'
def rd(p):return json.loads(p.read_text(encoding='utf8'))
def main():
 l=u.get_editor_subsystem(u.LevelEditorSubsystem);a=u.get_editor_subsystem(u.EditorActorSubsystem);assert l.load_level(T)
 # Re-read already saved level from disk; evaluate actual component mesh references, visibility and instance counts.
 aa=list(a.get_all_level_actors());source=collections.defaultdict(list);active=collections.Counter();lods={}; mats=collections.Counter();suns=[]
 sm=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
 for actor in aa:
  label=actor.get_actor_label(); k=label.split('_Cell_')[0];base=bool(re.fullmatch('QF_M[0-9]{4}',k))
  if isinstance(actor,u.DirectionalLight):suns.append([label,actor.get_component_by_class(u.DirectionalLightComponent).get_editor_property('intensity')])
  for c in actor.get_components_by_class(u.StaticMeshComponent):
   mesh=c.get_editor_property('static_mesh')
   if not mesh:continue
   vis=bool(c.get_editor_property('visible')) and not bool(actor.get_editor_property('hidden'));name=mesh.get_name();n=c.get_instance_count() if isinstance(c,u.InstancedStaticMeshComponent) else 1
   if base:source[k].append((name,n,vis))
   if vis:
    active[name]+=n
    if base and name not in lods:lods[name]=sm.get_lod_count(mesh)
    for mt in c.get_materials():
     if mt and mt.get_name().startswith('MI_QF_EPDM'):mats[mt.get_name()]+=1
 raw=list(csv.DictReader((M/'CoverageR2/prototypes.csv').open(encoding='utf-8-sig')));assert len(raw)==2240
 assert len(source)==2240 and set(source)=={r['prototype'] for r in raw}
 multis={'Siteworks R1','Vegetation R1','Vegetation R3','Vegetation R4','Vegetation R7'}
 errors=[];summary=collections.Counter();readbacks=[];expected=collections.Counter()
 sys.path.insert(0,str(M/'CampusGeometry'));from qf_instances import Campus
 c=Campus(M/'SiteworksR1');exp_by_group={'Siteworks R1':{n:c.prototypes[n]['row_count'] for n in c.prototypes}}
 for gr,path in [('Vegetation R1','FoliageKit/foliage-instances.json'),('Vegetation R3','BolesR3/output/bole-instances.json'),('Vegetation R4','HedgesR4/output/shrub-instances.json'),('Vegetation R7','MeadowsR7/output/meadow-instances.json')]:
  exp_by_group[gr]=dict(collections.Counter(r['prototype'] for r in rd(M/path)))
 for gr,counts in exp_by_group.items():
  for n,v in counts.items():
   if active[n]!=v:errors.append((gr,n,active[n],v))
 for r in raw:
  orig=r['prototype'];gr=r['exclusive_group'];n=int(r['source_instance_rows']);rr=source[orig]
  count=sum(v for _,v,_ in rr); visibles=dict(collections.Counter({name:sum(n for nm,n,vis in rr if name==nm and vis) for name,v,b in rr if b}));state='';target=r['target'] or orig
  if count!=n:errors.append((orig,'saved placements',count,n))
  if gr in multis:
   state='expanded via independently counted active native models'
   if visibles:errors.append((orig,'unexpected duplicated visible old surface',visibles))
  else:
   state='original Blender retained' if gr.startswith('Pre-existing') else 'native target active on original placements'
   if visibles!={target:n}:errors.append((orig,'expected '+target,visibles,n))
  summary[gr]+=1;readbacks.append((orig,gr,state,n,count,';'.join(visibles.keys()),target))
 with (M/'final_native_source_readback.csv').open('w',newline='',encoding='utf-8-sig') as out:
  w=csv.writer(out);w.writerow(('source','exclusive group','native binding','expected source placements','source actor rows','visible directly bound mesh','expected authored target'));w.writerows(readbacks)
 assert sum(int(r['source_instance_rows']) for r in raw)==85580
 if len(suns)!=1 or not all(mats[n]>0 for n in ['MI_QF_EPDM_Green','MI_QF_EPDM_Red']):errors.append(('lookdev',suns,dict(mats)))
 d=dict(map=T,passed=not errors,source_types=len(raw),source_placements=85580,newly_authored=1858,already_blender=382,groups=dict(summary),one_to_many_verification=exp_by_group,visible_material_bindings=dict(mats),directional_light=suns,actors=len(aa),errors=errors[:75],total_errors=len(errors))
 (M/'final_native_source_readback.json').write_text(json.dumps(d,indent=2),encoding='utf8')
 if errors:raise RuntimeError(str(errors[:7]))
try:main()
except Exception:(M/'final_native_readback_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
