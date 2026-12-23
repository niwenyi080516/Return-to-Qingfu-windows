# -*- coding: utf-8 -*-
from pathlib import Path
import json
p=Path(__file__).resolve().parents[1];m=p/'Migration';e=p/'Builds/Campus-Blender-Windows/Windows';v=m/'Proof/Campus-Blender-Windows'
r=json.loads(((m/'Proof/Campus-Blender-Windows-SurfaceFinal')/'verified-routes.json').read_text(encoding='utf8')); assert len(r)==5
g=json.loads((v/'Gameplay/checked-gameplay-audio.json').read_text(encoding='utf8'))
probe=v/'Gameplay-SurfaceFinal/checked-gameplay-audio.json'
if probe.is_file():g=json.loads(probe.read_text(encoding='utf8'))
a=g.get('actual_game_master_audio',{});audio=(f"主混音实录 {a['seconds']:.1f} 秒、{a['sample_rate']} Hz、峰值 {a['peak_dbfs']:.1f} dBFS。" if a.get('nonzero') else "独立声库30/30实际载入；离屏输出录音未证实有声，不作听感结论。")
read='''重返庆附 · Windows 桌面版
双击 ReturnToQingfuUE.exe。不要把 EXE 单独从本目录移走，Engine 和 ReturnToQingfuUE 是其运行依赖。
W/A/S/D 移动，鼠标环顾，Shift 冲刺，Ctrl 或 C 蹲下，空格跳跃。
E 与附近同学或座位互动，M 校园地图，J 同行手帐。倪文一不会自动跟随。
Esc 暂停；选择“退出游戏”，再选“确定退出到桌面”。在确认框按 Esc 返回，不会误退出。
网页版仍独立运行。电脑本地进度不会自动同步到网页。
'''
(e/'开始游玩.txt').write_text(read,encoding='utf-8-sig')
lines=['# 《重返庆附》UE5.9 桌面版验收','',read,'## 版本与场景','从 a6d0825 / v1.21.0 迁移，未替换线上网页版。真实 UE 最终关卡：CampusDesktop_Blender_Final。','2,240 个静态源原型、85,580 次历史放置，已关闭重开 UE 并逐项比对，误配 0。1,858 个使用新的 Blender 模型，382 个保留已证实的原 Blender 近景模型（其中6个增加远景LOD）；不是把全部2,240个都声称为新建。','新增建筑外壳、门窗和屋面、两校区运动场和各类设施、分株树冠与树井、灌木、草丛、花架。保留原布局与碰撞，塑胶面不种草、原指定篮球场边树位不动。渲染单太阳 78,000 lux；红绿塑胶使用独立颗粒 PBR。','三名校服角色均由冷启动原生UE读回38骨和真实贴图，九套动作独立读取；角色脸型、校徽沿用认可版本。','## 原生交互','测试用独立存档、在真正Windows EXE 中运行：地图、手帐、倪/王对话、邀请同行/原地等待/结束、坐下/起立、地图移动，暂停与二次退出。','本次可选同行实测移动 '+f'{g.get("companion_moved_cm",0)/100:.2f}'+' 米。','音效：'+audio,'## 显卡实测','RTX 5060 Laptop、1920×1080、High（sg=2、渲染比例 100%、无垂直同步），每处17秒移动采样，不代表所有情况都能保持60。','| 地点 | 平均 FPS | P95 整帧 ms | GPU中位 ms | 路线起点 |','|---|---:|---:|---:|---|']
for k,j in r.items():lines.append('| '+k+f" | {j['average_fps']:.1f} | {j['p95_frame_ms']:.2f} | {j['median_gpu_ms']:.2f} | "+('已验证' if j['valid_route_start'] else '未抵达，不计入')+' |')
lines+=['','## 证据与边界','在工程 Migration/Proof/Campus-Blender-Windows-SurfaceFinal 和 Campus-Blender-Windows/Gameplay-SurfaceFinal 下查看五条路线、同机位截图和交互测试。逐项静态模型读回：Migration/final_native_source_readback.csv 与 .json。','此版是 Windows 原生桌面作品，不是 Android/iOS 包。移动端、小显存电脑、全部手柄输入、每一种对话分支、每一处座位和连续数小时运行均未全量测试。','运动场与建筑、门和设备的外观已迁移；门扇/旗帜的所有网页端实时动作尚未逐项恢复。UE 原生相机/移动与网页版本并非逐帧相同。','保留首个可玩本地归档 Builds/Campus-FirstPlayable-Windows；本次未向新仓库发布。']
(p/'桌面版验收.md').write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')
