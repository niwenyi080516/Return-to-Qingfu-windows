# 校园近景网格

用 Blender 5.3.1 重建 83 个现有原型的 LOD0。原始映射表记录 29,528 个放置点，同一棵树包含树干与多根分枝。计数没有合并成独立树木或建筑数量。

| 原型 | 数量 | 源放置点 | 近景改动 |
| --- | ---: | ---: | --- |
| 建筑外墙 | 24 | 35 | 6,344 根平面窗梃改为带倒角的实体型材，保留洞口和玻璃 |
| 屋顶 | 37 | 54 | 檐口内侧收边，保持外轮廓 |
| 设施 | 7 | 12,056 | 路缘端缝、排水格栅横撑、围栏立柱和横杆接头、花池边饰 |
| 树干与树枝 | 11 | 13,344 | 树皮起伏，保留接口，增加锥形细分枝 |
| 灌木 | 4 | 4,039 | 调整叶缘曲线，保留原叶片折线和顶点色 |

源 GLB 共 404,182 个近景三角面。导出 528,916 个，按原型合计。原有 LOD1 及更远层级、屏幕尺寸、材质槽、实例变换与关卡保持不动。

## 重建与核对

从工程根目录运行 PowerShell 7。保存并关闭同工程编辑器，先为待替换的 83 个静态网格保留版本。UE 需要完整的编辑器子系统，使用后台模式。只需查看游戏时，直接使用已保存的静态网格。

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$editor = 'D:/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$project = (Resolve-Path ReturnToQingfuUE.uproject).Path
$script = (Resolve-Path Migration/GlobalModels/apply.py).Path.Replace('\','/')
& $blender -b -t 4 --factory-startup --python-exit-code 2 -P Migration/GlobalModels/build.py
if ($LASTEXITCODE) { throw 'Blender build failed' }
foreach ($verify in '0','1') {
    $env:QF_MODELS_VERIFY = $verify
    & $editor $project /Engine/Maps/Entry "-ExecutePythonScript=$script" -nullrhi -nosound -unattended -NoSplash -NoP4 -UTF8Output
    if ($LASTEXITCODE) { throw 'Static mesh import or verification failed' }
}
Remove-Item Env:QF_MODELS_VERIFY
```

`source.zip` 保存原工程 ArchitectureA、SiteworksR1、FixturesR3、BolesR3、HedgesR4 的 21 个近景 GLB 和原始清单计数。Blender 解压至 `Saved/GlobalModels/source`，校验边界、拓扑、法线属性、UV 与植物顶点色，并重新读取导出的 GLB。输出的 `manifest.json` 包含每个目标的路径、面数和本次导出文件的 SHA-256。

UE 在内存里暂存新网格，逐个比对远景面数、屏幕尺寸、材质及分区映射、简单碰撞与凸包数量。全部通过后才保存原地址资产。`ue.json` 供第二次独立启动回读。碰撞计数核对不覆盖游戏内逐点通行性测试。此脚本不会重存关卡、角色或材质。
