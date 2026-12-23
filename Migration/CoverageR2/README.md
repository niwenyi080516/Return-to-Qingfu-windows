# 《重返庆附》v1.21.0 UE5 静态资产覆盖审计 · R2
**核对对象** 原版 Git `a6d0825eeb97bdf9f10f59287846ecd05f028290`，原始校园 GLB（SHA-256）`c2ff7fa6dadc5aa6b29066431147be08809b677c3517d6ad571615d87f238ecc`。当前快照只为云端资产及映射核对，不是 Windows UE 导入、地图保存、实机帧率或成品评测。

**总账** 原始可见场景有 2,240 个不同的 QF_M ID，分别落在且仅落在一个处置组：1,858 个有已建替换模型的映射；382 个保留以前真正 Blender 制作的近模（其中 6 个另做远景 LOD）；0 个在本快照仍以原版作为回退。不同源渲染原型可能来自同一个 Blender 模型，而一个真实设施也可能含多种原型，此处没有把模块或 HISM 复制次数夸大为建筑件数。各包包含的 LOD、二次修订等也不重复累计。**模型替换数量本身并不是原版纯 Three.js 建模的数量**；查每行 source_origin 区分。
 
| 互斥组 | 源 ID | 原变换行 |
|---|---:|---:|
| Architecture A | 83 | 83 |
| Architecture B | 1002 | 1,002 |
| Architecture C | 58 | 58 |
| Architecture D | 176 | 176 |
| Architecture E | 113 | 113 |
| Pre-existing Blender (retained) | 376 | 9,988 |
| Siteworks R1 | 256 | 10,998 |
| Siteworks R2 | 40 | 40 |
| Siteworks R3 | 34 | 1,939 |
| Siteworks R4 | 63 | 63 |
| Vegetation R1 | 3 | 3 |
| Vegetation R2 | 9 | 57,314 |
| Vegetation R3 | 3 | 3 |
| Vegetation R4 | 13 | 3,645 |
| Vegetation R5: retained near + new distance LOD | 6 | 41 |
| Vegetation R6 | 3 | 112 |
| Vegetation R7 | 2 | 2 |

## 如何使用
* **prototypes.csv**：Excel 打开；每条 QF_M 编号一行，含原始来源、接管方、证据、目标、原材质和行数。`unresolved.csv` 仅列此快照未完成的 ID；未被新包接管时不要移除原模型。
* **audit.json**：互斥精确编号、计数、跨分类来源。**node-index.json** 关联原始 GLB 源 draw 节点；准确的节点内实例索引/归属、世界 TRS 见各安装包的 replacement/alias 清单。`provenance-files.json` 附源 .blend/.glb 文件字节、完整性摘要及经来源路由检验的基本 ID；本次另以 check-original-meshes.py 和 prior-geometry-proof.json 验证：所有 382 个保留近模、以及已被后续模型取代的另 254 个已知 Blender 原型，共 636/636 个成功复现源三角顺序、每个UV与每个仿射变换后角点坐标。1,067,682 个源三角，最大位置残差 0.027 毫米。此验证指原版几何来源，不是新资产是否上线。
* **coverage-rules.json**：源 QF_M1249 是南区台阶组命名下的两株绿灌木，不含踏步，唯一归植被 R4。明确禁止 Architecture C/Sculpt 的同号目标。仅当 R4 的真正资产成功加载、该地图正在使用这批映射时才隐藏基础；失败保持原版单份。
* **动态与运行时.md**：角色、移动构件、动画与材质/玩法的分母边界。**去重只代表授权映射一致，不等于地图中已切换。**
* **独立验证**：解压后运行 `python verify-portable.py`，也可附带源版 `manifest.json` 路径。重算全过程：保持源包目录命名，从共享资产根 `python ue5-native-coverage/audit.py --root .`，再运行 `python ue5-native-coverage/verify-portable.py ue5-fullmap-geometry/out/manifest.json`。脚本验证原型全集、行计数、独占归属、两级建筑替换归属对齐、重复替换/漏行情况，再由 native 用拒绝双渲染的预检复核。重新计算如果其他包更新，得到的快照可能不同。
* 对原本已由 Blender 制作的 382 个源原型优先保留可编辑源与验证路径，而非调用导出器后称它们是新雕刻；校服人物、纪念树身份和不确定设施原位保留。原版压缩导出按原分组与材质分割，不把所有未标记为 prior-Blender 的几何一律当作全新纯 Three.js 原型。

### 源类型交叉核对
* 新资产 · previous-Blender：254 个源原型。
* 新资产 · external authored grass components + Three.js-generated clump：2 个源原型。
* 新资产 · Three.js geometry or assembled surface, no pure Blender source asserted：1602 个源原型。
* 保留 · previous-Blender：382 个源原型。

完整来源位置及脚本见 prior-geometry-proof.json、check-original-meshes.py；把每个候选的实际三角形逐角和UV与被合并前的 Blender 导出比对，不用源文件名或原地不动作为“建模”证明。顺序是运行 audit.py → check-original-meshes.py → audit.py → verify-portable.py。native-acceptance.md 另列实机验收，不混同于本结果。
