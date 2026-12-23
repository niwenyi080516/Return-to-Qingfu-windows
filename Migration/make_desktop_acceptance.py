# -*- coding: utf-8 -*-
from pathlib import Path
import hashlib,json,zipfile,datetime,re
p=Path(__file__).resolve().parents[1];m=p/'Migration';proof=m/'Proof';final=proof/'Campus-Blender-Windows-SurfaceFinal';base=proof/'Campus-Blender-Windows'/'Gameplay-SurfaceFinal'; dist=p/'Builds'/'Campus-Blender-Windows'/'Windows'
def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def hash_(f):
 h=hashlib.sha256()
 with f.open('rb') as s:
  for b in iter(lambda:s.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def rel(f):return f.relative_to(p).as_posix()
r=read(final/'verified-routes.json');u=read(base/'checked-gameplay-audio.json');c=read(m/'final_native_source_readback.json');vs=read(m/'final_surfaces_verified.json');assert vs['verified'];shortcut=read(m/'desktop-shortcut-proof.json');pack=read(m/'portable_desktop.json')
assert c['passed'] and c['source_types']==2240 and c['source_placements']==85580
assert u['failures']==0 and u['pause_freezes_world'] and u['exit_requires_confirmation'] and u['cancel_quit_and_resume'] and u['actual_game_master_audio']['nonzero']
assert all(x['valid_route_start'] and x['valid_final_rig'] and x['ended_on_walkable_ground'] and x['walking_horizontal_cm']>800 and x['jump_rise_cm']>50 for x in r.values()) and len(r)==5
s=(base/'native-gameplay.log').read_text(encoding='utf8',errors='replace')
conditions={'configuration_loaded_on_every_route':all('r.EyeAdaptation.CachedLightingPreExposure:8.0' in (final/k/'native.log').read_text(encoding='utf8',errors='replace') and 'r.Shadow.Virtual.ResolutionLodBiasDirectional:0.5' in (final/k/'native.log').read_text(encoding='utf8',errors='replace') for k in r),'real_play_confirm_quit':u['actual_menu_confirm_selected'] and 'QF_FINAL_UI_QUIT selecting confirm option' in s and ('requestexit' in s.lower() or 'requesting exit' in s.lower()),'no_audio_clipping':u['actual_game_master_audio']['sample_clips']==0}
conditions['no_cooked_material_fallback_on_all_five_routes']=all(not re.search(r'Default Material will be used|Please fix material usage flag',(final/k/'native.log').read_text(encoding='utf8',errors='replace')) for k in r)
assert all(conditions.values()),conditions
d={'generated_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'platform':'Win64 packaged Development, UE 5.9.0 D3D12, RTX 5060 Laptop','project_source_commit':'a6d0825','map':c['map'],'surface_verification':vs,'physical_rendering':'VSM enabled; directional bias +0.5; native Lumen; sun 78000 lux; EV cache shift 8','package_exe':str(dist/'ReturnToQingfuUE.exe'),'launch_shortcut':shortcut['shortcut'],'files':[],'source_static_mesh_ids':c['source_types'],'source_placements':c['source_placements'],'new_blender_types':c['newly_authored'],'retained_verified_blender_types':c['already_blender'],'correct_native_source_coverage':c['passed'],'five_real_packaged_routes':{k:{'mean_fps':round(v['average_fps'],2),'p95_ms':round(v['p95_frame_ms'],2),'median_gpu_ms':round(v['median_gpu_ms'],2),'vsm_startup_warnings':v['shadow_queue_warnings']} for k,v in r.items()},'three_characters_38_bones':u['three_real_R2_38_bone_characters'],'gameplay_failures':u['failures'],'gameplay_queue_warnings':len(re.findall(r'Non-Nanite Marking Job Queue overflow',s)),'gameplay_proof':rel(base/'checked-gameplay-audio.json'),'audio_dbfs_peak':u['actual_game_master_audio']['peak_dbfs'],'checks':conditions,'evidence':[rel(final/'verified-routes.json'),rel(final/'01-same-camera-before-after.jpg'),rel(m/'final_native_source_readback.csv'),rel(m/'r2_fresh_disk_readback.json')],'portable_archive':pack,'limits':['No Android or iOS build','Web and native save states do not sync','Not every seat or dialogue branch manually tested','No blanket claim of all-time 60fps','Some web dynamic gates and flags not animated in this build']}
for f in [dist/'ReturnToQingfuUE.exe',dist/'ReturnToQingfuUE'/'Binaries'/'Win64'/'ReturnToQingfuUE.exe',*sorted((dist/'ReturnToQingfuUE'/'Content'/'Paks').glob('*.utoc'))]:
 assert f.is_file(),f;d['files'].append({'path':rel(f),'bytes':f.stat().st_size,'sha256':hash_(f)})
(m/'final_desktop_acceptance.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:d[k] for k in ('five_real_packaged_routes','gameplay_queue_warnings','audio_dbfs_peak','launch_shortcut','portable_archive')},ensure_ascii=False))
