# -*- coding: utf-8 -*-
from pathlib import Path
import json,subprocess
p=Path(__file__).resolve().parents[1];m=p/'Migration';archive='Campus-Blender-Windows';proof=m/'Proof';final=proof/(archive+'-SurfaceFinal');game=proof/archive/'Gameplay-SurfaceFinal'; readme=p/'桌面版验收.md'
a=json.loads((m/'final_desktop_acceptance.json').read_text(encoding='utf8'))
s=readme.read_text(encoding='utf-8-sig')
if '## 启动与回退' not in s:
 s+='\n## 启动与回退\n桌面快捷方式：'+a['launch_shortcut']+'。桌面只放入口，完整游戏与依赖留在本机工程的 Builds 文件夹。便携包：Builds/ReturnToQingfu-Windows-Blender.zip；请整包解压再运行，不要单独拷走 EXE。\n只想游玩旧版，可直接运行 Builds/Campus-FirstPlayable-Windows/Windows/ReturnToQingfuUE.exe，不必降级原始工程。另存后复现基线，可用 git worktree add --detach ../QingfuUE-first-playable campus-first-playable-v1；查看当前版本可用 git show campus-blender-windows-v1。没有改动网页版或发布新仓库。\n'
 readme.write_text(s,encoding='utf-8-sig')
s=readme.read_text(encoding='utf-8-sig')
if '## 已知启动表现' not in s:
 rs=a['five_real_packaged_routes'];warn=', '.join(k+' '+str(v['vsm_startup_warnings'])+'次' for k,v in rs.items() if v['vsm_startup_warnings']) or '无'
 s+='\\n## 已知启动表现\\n已重新 cook 所有 5,464 项，复核南北田径场真实输出：绿人工草、白线和红跑道与真实材质已恢复，非着色器缺失的灰色格。\\n本机五个样段中瞬时虚拟阴影标记队列提示：'+warn+'。这是与预曝光红字不同的启动性能提示；未人为屏蔽。平均帧率不保证每帧稳定。\\n'
 readme.write_text(s,encoding='utf-8-sig')
paths=[p/'Config/DefaultEngine.ini',p/'Source/ReturnToQingfuUE/QingfuNativeUXTest.inl',readme,*[m/x for x in ['make_desktop_acceptance.py','record_desktop_release.py','install_desktop_shortcut.ps1','assemble_final_proof.py','run_packaged_qa.py','run_native_ux_qa.py','build_release_readme.py','package_portable_game.py','final_desktop_acceptance.json','desktop-shortcut-proof.json','portable_desktop.json','final_native_source_readback.csv','final_native_source_readback.json','r2_fresh_disk_readback.json']],final/'verified-routes.json',final/'01-same-camera-before-after.jpg',game/'real-gameplay.json',game/'checked-gameplay-audio.json',*sorted(game.glob('*.jpg'))]
for sub in sorted(final.iterdir()):
 if sub.is_dir():paths += [sub/'native-route.json',sub/'01-spawn.jpg',sub/'02-route.jpg']
# Include all specifically identified materially altered UE assets, without staging unrelated files.
for path, flags in json.loads((m/'cooked_material_repairs.json').read_text())['changed']+json.loads((m/'cooked_smu_repairs.json').read_text())['explicitly_saved']:
 assert path.startswith('/Game/')
 asset=p/'Content'/(path[6:].split('.')[0]+'.uasset')
 if asset not in paths:paths.append(asset)
for n in ['fix_cooked_surfaces.py','fix_cooked_smus.py','cooked_material_repairs.json','cooked_smu_repairs.json','final_surfaces_verified.json','check_field_pixels.py']:paths.append(m/n)
for yy in [m/'show_fixed_sports.py',final/'sports-before-after.jpg',final/'native-campus-tour.jpg']:paths.append(yy)
for f in paths:assert f.is_file(),f
def git(*args,check=True):
 r=subprocess.run(['git','-c','user.name=Qingfu migration','-c','user.email=local@qingfu.invalid','-c','gc.auto=0',*args],cwd=p,check=check,capture_output=True,text=True,encoding='utf8',errors='replace')
 return r.stdout.strip()
# Local independent repository. No user saves, private credentials or live binaries.
rel=[x.relative_to(p).as_posix() for x in paths];git('add','--',*rel)
staged=set(git('-c','core.quotepath=false','diff','--cached','--name-only').splitlines())
unexpected=staged.difference(rel)
if unexpected:raise RuntimeError('Unexpected staged paths, will not include in final commit: '+repr(unexpected))
tag='campus-blender-windows-v1'
if staged:
 if git('tag','--list',tag):raise RuntimeError('Final tag already exists; abort rather than replace')
 git('commit','-m','Package Blender-authored native campus and verify desktop shortcut, real gameplay and five RTX routes')
head=git('rev-parse','HEAD')
if not git('tag','--list',tag):git('tag','-a',tag,'-m','Real Windows RTX 5060 desktop release: verified full campus, R2 player, native interactions and shortcut')
assert git('rev-list','-n','1',tag)==head
print('commit='+head+'; tag='+tag+'; tracked release evidence files='+str(len(paths)))
