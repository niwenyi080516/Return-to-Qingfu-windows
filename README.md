# 重返庆附 · Windows 桌面版

《重返庆附》的 Unreal Engine 5.9 原生桌面工程。主关卡为 `Content/Qingfu/Maps/CampusDesktop_Blender_PhysicalFinish.umap`。

高画质和极高画质默认启用[近景植被与足球场](Migration/GreenDetail/README.md)。进入游戏后可通过控制台 `qf.GreenDetail 0` 和 `qf.GreenDetail 2` 在同一机位对比，`qf.GreenDetail 1` 恢复按植被质量自动选择。

## 本地开发

1. 安装 Unreal Engine 5.9 及对应的 Windows C++ 构建工具。
2. 克隆仓库。
3. 用 UE 5.9 打开 `ReturnToQingfuUE.uproject`，按提示生成项目文件并编译 `ReturnToQingfuUE` 模块。
4. 打开主关卡，在编辑器中运行。

仓库只保存源工程，不含本机的 `Binaries/`、`Intermediate/`、`Saved/`、`DerivedDataCache/` 和 `Builds/` 等生成或打包产物。首次打开需要编译；打包版请在本地构建。

## 目录

| 路径 | 内容 |
| --- | --- |
| `Source/` | C++ 玩法、角色动画、音频与原生交互代码 |
| `Content/` | 关卡、角色、模型、材质等 Unreal 资产 |
| `Config/` | 工程配置 |
| `AudioSource/` | 音频源素材与许可说明 |
| `Tools/` | 导入工具 |
| `Migration/` | 资产迁移脚本、生成源与验证记录 |
| `桌面版验收.md` | 桌面版验收内容与测试边界 |

## 协作提醒

- 仓库包含较多 `.uasset`、`.umap` 等二进制资产，首次克隆和拉取会稍慢。
- 请不要提交 `Binaries/`、`Intermediate/`、`Saved/`、`DerivedDataCache/`、`Builds/` 或编辑器自动生成的缓存。
- 后续新增大型资产前，先约定使用 Git LFS 或共享资产库，避免仓库继续膨胀。
- 建议在独立分支开发，通过 Pull Request 合并到 `main`。
