# 两校区近景植被与足球场

Windows 基线为 `aaeff3d`。网页版依据 `e266568` 的 `understory.ts`、`pitch.ts`、`assets/privet.webp` 和 `assets/planting.glb`。保留正式关卡、原树冠、现有植物、球场三层法线、低反光材质、人物与存档。

## 在游戏里检查

打开 `CampusDesktop_Blender_PhysicalFinish` 后进入游戏。控制台命令 `qf.GreenDetail 0` 隐藏新增层，`qf.GreenDetail 2` 强制显示，`qf.GreenDetail 1` 恢复自动选择。默认只在植被质量为高或更高时显示。效果在运行时生成。

- 校训石和林荫道一带看修剪灌木外侧的折叶、树干纹理、涂白段和小花。新增部分按原实例的空间变换批量生成，四种枝叶在 9.5 米处裁剪，树干为 13 米，花卉为 7.5 米。新增层禁用碰撞、导航、距离场和动态间接光，只让灌木额外投射阴影。
- 北场中心为 (-155, -92) 米，草面高 1.54 米。南场中心为 (-140, 150) 米，草面高 0.029 米。白线、罚球点和门前磨损在新草叶上按网页版公式计算。北区升旗台按 6.4 × 11.2 米裁剪。每平方米 5,184 片立体草叶，单块 7,776 个三角面。摄像机周围最多 97 块，共 754,272 个候选三角面。离开场地清空实例。约 2.45 到 4.05 米间逐渐压低草尖。
- 启用时重点检查两场中线与底图叠合、升旗台边缘、目标密集花坛和传送后的帧时。使用相同机位与天气对比 0 和 2。不要用本次验证小场景的帧率代替正式校园。

## 可编辑源与再生成

`Qingfu_GreenDetail.blend` 中第一组是独立网格，第二组保留尺寸参考，第三组是植栽预览。前两组默认隐藏。Blender 中取消隐藏后可单独编辑。实际游戏使用 `Content/Qingfu/GreenDetail` 下打包的原生资产。原型生成脚本从 Windows 自带 GLB 读取枝梢、树皮截面及网格外壳，并从网页版读取叶片图集和花卉。

如需重新生成，使用 PowerShell 7 在 Windows 仓库根目录运行。环境变量 QFWEB 指向网页版工作区，BLENDER 和 UE_EDITOR 分别指向 Blender 与对应引擎的 UnrealEditor-Cmd.exe。工程须已编译。仅修改脚本或源模型后需重新生成。

```powershell
$env:QFROOT = (Get-Location).Path
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 2 -P Migration/GreenDetail/build.py
if ($LASTEXITCODE) { throw 'Blender build failed' }
$project = (Resolve-Path ReturnToQingfuUE.uproject).Path
$script = (Resolve-Path Migration/GreenDetail/import_ue.py).Path.Replace('\','/')
foreach ($phase in '0','1') {
    $env:QF_VERIFY = $phase
    & $env:UE_EDITOR $project /Engine/Maps/Entry "-ExecutePythonScript=$script" -nullrhi -RenderOffscreen -Unattended -NoSound -NoP4 -NoSplash
    if ($LASTEXITCODE) { throw 'UE editor failed' }
    if (!(Select-String -Path 'Saved/Logs/ReturnToQingfuUE.log' -SimpleMatch 'QF_OK 8')) { throw 'Expected import or readback marker missing' }
}
Remove-Item Env:QF_VERIFY
```

生成文件和中间 GLB 位于 `Saved/GreenDetail`。仓库中保存了这一版的 Blender 文件、面数和边界清单、UE 回读结果。GLB 传递网格、UV 和顶点色，UE 材质由导入脚本绑定。在 Unreal Automation 中运行 `Qingfu.GreenDetail.BothPitches` 检查两场有效地块数、球场边缘、高度门限、跨格位置稳定性和升旗台。

## 本次验证边界

本机使用 Blender 5.3 和 UE 5.8.4。源工程指定的 UE 5.9 与正式地图保持原样。独立测试副本为 5.8 适配了已有的录音测试函数，并允许验收摄影模式在无角色的测试关卡中运行。正式工程没有合入这些兼容改动。测试场景复用 Windows 的树干和灌木源网格、网页版的花卉、Windows 球场纹理及双场坐标。测试墙面、铺装、球场底色与光照是简化的对照环境。尚未在 5.9 正式地图中验证整校加载、远景、碰撞、长时间帧时与打包。
