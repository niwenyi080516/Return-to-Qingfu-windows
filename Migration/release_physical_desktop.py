# -*- coding: utf-8 -*-
from pathlib import Path
import json,sys
P=Path(__file__).resolve().parents[1];M=P/'Migration';b=P/'Builds/Campus-Physical-Finish-Windows/Windows';proof=M/'Proof';game=proof/'Campus-Physical-Finish-Windows';shots=proof/'PhysicalFinish'
data=lambda f:json.loads(f.read_text(encoding='utf-8-sig'))
visual=data(shots/'native-surface-comparison.json');assert len(visual['names'])==8 and visual['material_or_exposure_warnings']==[] and (shots/'visual-signoff.json').exists()
routes=data(game/'verified-routes.json');assert set(routes)=={'NorthCourt','NorthPlaza','SouthTrack','WestPassage','WestBuildings'},list(routes)
for k,r in routes.items():
 assert r['valid_route_start'] and r['ended_on_walkable_ground'] and r['valid_final_rig'] and r['walking_horizontal_cm']>800 and r['jump_rise_cm']>50 and r['viewport_width']==1920 and r['viewport_height']==1080,(k,r)
ux=data(game/'Gameplay-SurfaceFinal/checked-gameplay-audio.json');assert ux['failures']==0 and ux['pause_freezes_world'] and ux['cancel_quit_and_resume'] and ux['actual_menu_confirm_selected'] and ux['actual_game_master_audio']['nonzero']
assert data(M/'physical_finish_disk_verified.json')['audited_component_mesh_types']==1745 and (b/'ReturnToQingfuUE.exe').is_file()
a=(M/'install_desktop_shortcut.ps1').read_text(encoding='utf-8-sig');a=a.replace('Builds\\Campus-Blender-Windows\\Windows','Builds\\Campus-Physical-Finish-Windows\\Windows')
a=a.replace('Proof\\Campus-Blender-Windows\\Gameplay-SurfaceFinal','Proof\\Campus-Physical-Finish-Windows\\Gameplay-SurfaceFinal').replace('Proof\\Campus-Blender-Windows-SurfaceFinal\\verified-routes','Proof\\Campus-Physical-Finish-Windows\\verified-routes')
a=a.replace('final_surfaces_verified.json','Proof\\PhysicalFinish\\visual-signoff.json')
a=a.replace('$allowed=@($exe,','$allowed=@($exe,(Join-Path $project "Builds\\Campus-Blender-Windows\\Windows\\ReturnToQingfuUE.exe"),')
a=a.replace('desktop-shortcut-proof.json','physical-desktop-shortcut-proof.json')
(M/'activate_physical_desktop.ps1').write_text(a,encoding='utf-8-sig')
j=data(M/'physical_finish_application.json');s=data(M/'physical_finish_special_report.json');disk=data(M/'physical_finish_disk_verified.json')
rows=''.join('|'+k+'|'+str(round(v['average_fps'],1))+'|'+str(round(v['p95_frame_ms'],2))+'|\n' for k,v in routes.items())
txt=f'''# 《重返庆附》Windows 物理材质修订版

## 运行及回退
- 新版：{b / 'ReturnToQingfuUE.exe'}
- 原桌面版仍在：{P / 'Builds/Campus-Blender-Windows/Windows/ReturnToQingfuUE.exe'}
- 只修改独立 Windows 工程；网页版、原可执行、原最终关卡、几何、骨架和碰撞均未覆盖。
- 独立地图：{disk['map']}。可用本地标签 campus-physical-finishes-v2 与 campus-blender-windows-v1 比较或另建工作树。

## 原因与改动
用户截图里的 25 套座椅、56 盏灯和 17 组垃圾桶使用 Blender 顶点颜色。UE 导入的静态网格仍含原始颜色，但此前发布版的实例着色路径没有在游戏中显示这些颜色。新版给确认使用顶点色且没有底图的材质连入原始的线性 RGB，一次相乘，未将整件设施涂成单色。木条/铜件、路灯分色、蓝绿色分类桶分别保留其原色。
- 关卡重新读取了 {disk['audited_component_mesh_types']} 个可见静态网格类型，{disk['effective_mat_ids']} 个实际使用的材质。{disk['physical_mat_ids']} 个此次新变体；部分已经带正确贴图的表面、现有路缘和两种运动区专用层保留。
- 非替换色：原窗玻璃、砖墙、蓝瓦等保留底色或纹理。按材质使用带实际尺度的反射/微粗糙度、保留原法线和已有粗糙度图；有色玻璃窗未错误改成透空。纯植被保留叶色、冠层实例色及遮罩，叶片双面透光，树干、土、树池分开。
- 三个角色的校服只叠加轻微可过滤织纹，原色图、脸、头发、手、校徽、动作未动。实机日志确认：{', '.join(visual['cloth_users'])}。
- 新关卡可读取的有色设施原型：{len(disk['street_fixtures'])} / 22。无未赋值或实例化使用失败。

## 同机位实图及性能
同一台电脑、相同八个点；左栏为已发布 v1 关卡在本机 UE -game 的基线，右栏为新版打包 EXE：{shots}。StreetFurniture-BeforeAfter.jpg 为三种设施前后对照，CampusSamples-BeforeAfter.jpg 为另外五张实景。完整固定机位原截图另附。
RTX 5060 Laptop，1920×1080 High，实际 Windows 可执行短路线：

|路线|平均 FPS|P95 帧时 ms|
|---|---:|---:|
{rows}
实机原生第三人称行走/跳跃、存档保护的互动、Esc 暂停/取消与退出、立体声音频读回均回归测试。
这些短路线与八个固定机位不是全图每个像素或每台设备的性能保证。未实测手机，没有 APK/iOS 包；材质参数为以原参考为据的游戏画面估计，并非实地仪器测量。未对交通、门扇等既有功能作新增承诺。
'''
(M/'README-Physical-Finishes-Windows.md').write_text(txt,encoding='utf8')
print('Independent physical build and acceptance gates checked; activation script prepared.')
