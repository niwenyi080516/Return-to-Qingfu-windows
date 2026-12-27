# 参考与来源

- Windows 工程 [aaeff3d](https://github.com/niwenyi080516/Return-to-Qingfu-windows/tree/aaeff3d05a4e45b19da1aec3aea83d3e63a52152) 的 Migration/GlobalModels/source.zip 提供四种灌木和两种树干的源网格。按顶点和射线交点决定枝梢位置。树干依据九段横截面重建断续纵向纹理，原型最终外观还取决于正式地图中的实例缩放和光照。
- 网页版 [e266568](https://github.com/niwenyi080516/ReturnToQingfu/tree/e2665681c36ab0de6f9ee4320fda54ea820de1b0) 的 renders/green-122/hedge.jpg、blades.jpg 为本地侧前景和低机位参考。目标是恢复上层枝叶、可分辨的花蕊与贴地白线。src/understory.ts 提供 UV 窗口，src/pitch.ts 提供圈线、禁区、修剪带与草叶近距覆盖方式。
- privet.webp 来自网页版已处理的 [Poly Haven Shrub 04](https://polyhaven.com/a/shrub_04) 叶片与透明图集，使用 [CC0](https://polyhaven.com/license) 授权。已打包到 Blender 文件与 UE 纹理。其他工程素材沿用原项目授权。
- UE 测试场地的法线与遮蔽纹理来自 Migration/MaterialLookdev/Textures。对照图使用相同的曝光补偿、相机与光照。不同测试场景之间不作像素比较。
