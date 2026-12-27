"""Blender 5.3 PBR Material Library & 1024x1024 Seamless Texture Authoring for Return to Qingfu.
Follows /materials & /blender-modeler conventions:
- Organizes preview swatches under COL_MaterialSwatches (SM_Swatch_*)
- Authors MAT_* Principled BSDF masters (Turf Grass, EPDM Red/Green, Masonry, Wood, Glass, Painted Metal)
- Exports tileable 1024x1024 DirectX normal maps (*_N.png) and linear ORM/mask maps (*_ORM.png)
  for direct UE 5.9 import.
"""
from pathlib import Path
import math
import numpy as np
import bpy

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'Migration' / 'MaterialLookdev'
TEX = OUT / 'Textures'
TEX.mkdir(parents=True, exist_ok=True)


def periodic_field(rng, n, cells):
    a = rng.normal(size=(cells, cells)).astype(np.float32)
    uv = (np.arange(n, dtype=np.float32) * cells / n)
    idx = np.floor(uv).astype(np.int32)
    w = uv - idx
    w = w * w * (3.0 - 2.0 * w)
    idx1 = (idx + 1) % cells
    # Separable bicubic-smoothstep interpolation with periodic wrap
    tmp = a[:, idx] * (1.0 - w)[None, :] + a[:, idx1] * w[None, :]
    out = tmp[idx, :] * (1.0 - w)[:, None] + tmp[idx1, :] * w[:, None]
    std = float(out.std())
    return (out - float(out.mean())) / (std if std > 1e-6 else 1.0)


def periodic_fbm(rng, n, octaves):
    acc = np.zeros((n, n), dtype=np.float32)
    for cells, amp in octaves:
        acc += periodic_field(rng, n, cells) * float(amp)
    std = float(acc.std())
    return (acc - float(acc.mean())) / (std if std > 1e-6 else 1.0)


def periodic_voronoi(rng, n, grid):
    """Fast vectorized periodic Voronoi (F1, F2, cell_tone) on n x n grid."""
    pts_x = (np.arange(grid, dtype=np.float32)[None, :] + rng.uniform(0.12, 0.88, size=(grid, grid)).astype(np.float32))
    pts_y = (np.arange(grid, dtype=np.float32)[:, None] + rng.uniform(0.12, 0.88, size=(grid, grid)).astype(np.float32))
    cell_tone = rng.uniform(0.0, 1.0, size=(grid, grid)).astype(np.float32)

    coord = np.arange(n, dtype=np.float32) * (grid / float(n))
    gx = np.floor(coord).astype(np.int32)
    gy = np.floor(coord).astype(np.int32)
    px = coord[None, :]
    py = coord[:, None]

    f1 = np.full((n, n), 1e9, dtype=np.float32)
    f2 = np.full((n, n), 1e9, dtype=np.float32)
    tone = np.zeros((n, n), dtype=np.float32)

    for dy in (-1, 0, 1):
        cy = (gy + dy) % grid
        oy = dy * 0.0
        for dx in (-1, 0, 1):
            cx = (gx + dx) % grid
            # Cell center in continuous grid space relative to wrapped cell
            tx = pts_x[cy[:, None], cx[None, :]]
            ty = pts_y[cy[:, None], cx[None, :]]
            ddx = tx - px
            ddy = ty - py
            # Wrap difference into [-grid/2, grid/2]
            ddx -= np.round(ddx / grid) * grid
            ddy -= np.round(ddy / grid) * grid
            d2 = ddx * ddx + ddy * ddy
            better1 = d2 < f1
            better2 = (~better1) & (d2 < f2)
            f2 = np.where(better1, f1, np.where(better2, d2, f2))
            f1 = np.where(better1, d2, f1)
            tone = np.where(better1, cell_tone[cy[:, None], cx[None, :]], tone)

    return np.sqrt(np.maximum(f1, 1e-8)), np.sqrt(np.maximum(f2, 1e-8)), tone


def height_to_directx_normal(h, strength):
    """Compute tileable DirectX tangent-space normal map (+X right, -Y down, +Z up)."""
    # Periodic Sobel derivatives
    hl = np.roll(h, 1, axis=1)
    hr = np.roll(h, -1, axis=1)
    hu = np.roll(h, 1, axis=0)
    hd = np.roll(h, -1, axis=0)
    hlu = np.roll(hl, 1, axis=0)
    hru = np.roll(hr, 1, axis=0)
    hld = np.roll(hl, -1, axis=0)
    hrd = np.roll(hr, -1, axis=0)

    dx = ((hr - hl) * 2.0 + (hru - hlu) + (hrd - hld)) * 0.125
    dy = ((hd - hu) * 2.0 + (hld - hlu) + (hrd - hru)) * 0.125

    nx = -dx * strength
    ny = dy * strength  # DirectX green-down convention for UE5 (flip_green_channel=False)
    nz = np.ones_like(h, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len
    return np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)


def save_png(path, rgb_float):
    """Save H x W x 3 float [0,1] array via Blender Image API (zero extra deps)."""
    h, w, _ = rgb_float.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(rgb_float, 0.0, 1.0)
    # Blender image pixels are bottom-to-top
    flat = rgba[::-1, :, :].ravel()
    img = bpy.data.images.new(path.stem, width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(flat)
    img.filepath_raw = str(path)
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def build_turf_grass(n=1024):
    """1024x1024 dense soccer grass turf (32 cm world period = 0.31 mm/px)."""
    rng = np.random.default_rng(20261227)
    # Underlying turf cushion + dark crumb infill micro-bed
    bed = periodic_fbm(rng, n, [(16, 0.45), (48, 0.35), (128, 0.20)])
    bed_n = np.clip(0.18 + 0.08 * bed, 0.05, 0.34)
    lay_angle = periodic_field(rng, n, 12) * 0.55 + periodic_field(rng, n, 32) * 0.25

    height = bed_n.copy()
    tip_var = np.full((n, n), 0.46, dtype=np.float32)
    blade_mask = np.zeros((n, n), dtype=np.float32)

    # Scatter 175,000 overlapping grass blades with directional mow lay & curved cross-section
    num_blades = 175000
    x0 = rng.integers(0, n, size=num_blades, dtype=np.int32)
    y0 = rng.integers(0, n, size=num_blades, dtype=np.int32)
    theta = lay_angle[y0, x0] + rng.normal(0.0, 0.62, size=num_blades).astype(np.float32)
    dx = np.cos(theta)
    dy = np.sin(theta)
    px = -dy
    py = dx
    length = rng.integers(10, 26, size=num_blades, dtype=np.int32)
    b_peak = rng.uniform(0.62, 1.0, size=num_blades).astype(np.float32)
    b_tone = np.clip(0.50 + rng.normal(0.0, 0.14, size=num_blades), 0.16, 0.86).astype(np.float32)

    for step in range(26):
        alive = step < length
        if not np.any(alive):
            break
        t = (step / np.maximum(length.astype(np.float32), 1.0))
        # Blade rises smoothly from root to bright arching tip
        profile = (0.30 + 0.70 * np.sin(t * (math.pi * 0.68))) * b_peak
        cx = (x0[alive] + np.rint(step * dx[alive]).astype(np.int32)) % n
        cy = (y0[alive] + np.rint(step * dy[alive]).astype(np.int32)) % n
        prof_a = profile[alive]
        tone_a = b_tone[alive] * (0.86 + 0.24 * t[alive])
        # Center spine of blade
        np.maximum.at(height, (cy, cx), prof_a)
        np.maximum.at(blade_mask, (cy, cx), np.minimum(1.0, prof_a * 1.15))
        tip_var[cy, cx] = np.where(prof_a >= height[cy, cx] - 0.02, tone_a, tip_var[cy, cx])
        # Blade side shoulders (narrower toward tip)
        if step < 19:
            side_prof = prof_a * 0.78
            for s in (-1, 1):
                sx = (cx + np.rint(s * px[alive]).astype(np.int32)) % n
                sy = (cy + np.rint(s * py[alive]).astype(np.int32)) % n
                np.maximum.at(height, (sy, sx), side_prof)
                np.maximum.at(blade_mask, (sy, sx), np.minimum(1.0, side_prof))

    # Add subtle micro clump height variation
    clump = periodic_fbm(rng, n, [(8, 0.55), (24, 0.30), (64, 0.15)])
    height = np.clip(height * (0.92 + 0.08 * clump), 0.0, 1.0)

    normal_rgb = height_to_directx_normal(height, strength=3.8)
    # R = Blade AO/Height [0.56..1.0], G = Roughness [0.58..0.94], B = Blade/Clump color var [0.18..0.85]
    ao = np.clip(0.54 + 0.46 * height, 0.54, 1.0)
    rough = np.clip(0.94 - 0.34 * blade_mask + 0.05 * periodic_field(rng, n, 96), 0.58, 0.96)
    color_var = np.clip(0.70 * tip_var + 0.30 * (0.50 + 0.14 * clump), 0.16, 0.86)
    orm_rgb = np.stack([ao, rough, color_var], axis=-1)

    save_png(TEX / 'T_QF_TurfGrass_N.png', normal_rgb)
    save_png(TEX / 'T_QF_TurfGrass_ORM.png', orm_rgb)
    print(f'TURF_OK ao=[{ao.min():.2f},{ao.max():.2f}] rough=[{rough.min():.2f},{rough.max():.2f}] meanR={rough.mean():.2f}')


def build_epdm_granules(n=1024):
    """1024x1024 compacted EPDM rubber track & court granules (26 cm world period = 0.25 mm/px)."""
    rng = np.random.default_rng(20261228)
    # Coarse rubber granules (~3.0 mm) + fine packed filler crumbs (~1.5 mm)
    f1_a, f2_a, tone_a = periodic_voronoi(rng, n, 82)
    f1_b, f2_b, tone_b = periodic_voronoi(rng, n, 158)

    # Rounded-faceted granule dome profiles with crisp recessed crevices between crumbs
    edge_a = np.clip((f2_a - f1_a) * 2.8, 0.0, 1.0)
    dome_a = np.clip(1.0 - (f1_a * 1.48) ** 2.1, 0.0, 1.0) * (0.35 + 0.65 * edge_a)

    edge_b = np.clip((f2_b - f1_b) * 2.6, 0.0, 1.0)
    dome_b = np.clip(1.0 - (f1_b * 1.52) ** 2.0, 0.0, 1.0) * (0.30 + 0.70 * edge_b)

    micro_grit = periodic_fbm(rng, n, [(192, 0.55), (384, 0.45)])
    macro_roll = periodic_fbm(rng, n, [(6, 0.65), (18, 0.35)])

    use_a = dome_a >= (dome_b * 0.76)
    granule_h = np.where(use_a, dome_a, dome_b * 0.76)
    granule_tone = np.where(use_a, tone_a, tone_b)

    height = np.clip(granule_h * 0.88 + 0.08 * (micro_grit * 0.25 + 0.5) + 0.04 * (macro_roll * 0.2 + 0.5), 0.0, 1.0)
    normal_rgb = height_to_directx_normal(height, strength=4.6)

    # R = Inter-crumb cavity AO [0.60..1.0], G = Gritty rubber roughness [0.66..0.96], B = Crumb fleck [0.32..0.68]
    ao = np.clip(0.58 + 0.42 * np.power(granule_h, 0.65), 0.58, 1.0)
    # Matte rubber crumbs with tiny polyurethane micro-glints on raised rounded tops
    rough = np.clip(0.95 - 0.24 * np.power(granule_h, 1.4) + 0.045 * micro_grit, 0.66, 0.97)
    fleck = np.clip(0.50 + (granule_tone - 0.50) * 0.34 + 0.04 * macro_roll, 0.30, 0.70)
    orm_rgb = np.stack([ao, rough, fleck], axis=-1)

    save_png(TEX / 'T_QF_EPDM_Detail_N.png', normal_rgb)
    save_png(TEX / 'T_QF_EPDM_Detail_ORM.png', orm_rgb)
    print(f'EPDM_OK ao=[{ao.min():.2f},{ao.max():.2f}] rough=[{rough.min():.2f},{rough.max():.2f}] meanR={rough.mean():.2f}')


def build_stone_micro(n=1024):
    """1024x1024 architectural masonry, stone paver & plaster micro-grain (64 cm period)."""
    rng = np.random.default_rng(20261229)
    fine = periodic_fbm(rng, n, [(64, 0.40), (160, 0.35), (340, 0.25)])
    pores_f1, pores_f2, _ = periodic_voronoi(rng, n, 96)
    pores = np.clip((pores_f1 - 0.14) * 4.5, 0.0, 1.0)
    broad = periodic_fbm(rng, n, [(6, 0.55), (16, 0.30), (36, 0.15)])

    height = np.clip(0.52 + 0.16 * fine - 0.12 * (1.0 - pores) + 0.08 * broad, 0.0, 1.0)
    normal_rgb = height_to_directx_normal(height, strength=2.4)

    ao = np.clip(0.76 + 0.24 * height, 0.74, 1.0)
    rough = np.clip(0.84 - 0.08 * fine + 0.06 * (1.0 - pores), 0.68, 0.96)
    tone = np.clip(0.50 + 0.09 * fine + 0.08 * broad, 0.26, 0.74)
    orm_rgb = np.stack([ao, rough, tone], axis=-1)

    save_png(TEX / 'T_QF_StoneMicro_N.png', normal_rgb)
    save_png(TEX / 'T_QF_StoneMicro_ORM.png', orm_rgb)
    print(f'STONE_OK ao=[{ao.min():.2f},{ao.max():.2f}] rough=[{rough.min():.2f},{rough.max():.2f}] meanR={rough.mean():.2f}')


def build_blender_material_library():
    """Author reusable Blender 5.3 master material library per /materials & /blender-modeler."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new('COL_MaterialSwatches')
    bpy.context.scene.collection.children.link(col)

    def make_mat(name, base_rgba, rough, metallic=0.0, normal_file=None, orm_file=None):
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes.get('Principled BSDF')
        bsdf.inputs['Base Color'].default_value = base_rgba
        bsdf.inputs['Roughness'].default_value = rough
        bsdf.inputs['Metallic'].default_value = metallic
        if normal_file and (TEX / normal_file).exists():
            img_n = bpy.data.images.load(str(TEX / normal_file))
            img_n.colorspace_settings.name = 'Non-Color'
            tn = nt.nodes.new('ShaderNodeTexImage')
            tn.image = img_n
            tn.location = (-600, -220)
            nm = nt.nodes.new('ShaderNodeNormalMap')
            nm.location = (-280, -220)
            nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
            nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
        if orm_file and (TEX / orm_file).exists():
            img_o = bpy.data.images.load(str(TEX / orm_file))
            img_o.colorspace_settings.name = 'Non-Color'
            to = nt.nodes.new('ShaderNodeTexImage')
            to.image = img_o
            to.location = (-600, 140)
            sep = nt.nodes.new('ShaderNodeSeparateColor')
            sep.location = (-320, 140)
            nt.links.new(to.outputs['Color'], sep.inputs['Color'])
            nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
        return mat

    specs = [
        ('MAT_SoccerTurf_GrassA', (0.045, 0.390, 0.032, 1.0), 0.78, 0.0, 'T_QF_TurfGrass_N.png', 'T_QF_TurfGrass_ORM.png'),
        ('MAT_SoccerTurf_GrassB', (0.026, 0.255, 0.020, 1.0), 0.80, 0.0, 'T_QF_TurfGrass_N.png', 'T_QF_TurfGrass_ORM.png'),
        ('MAT_Track_EPDM_Red',    (0.460, 0.095, 0.068, 1.0), 0.84, 0.0, 'T_QF_EPDM_Detail_N.png', 'T_QF_EPDM_Detail_ORM.png'),
        ('MAT_Track_EPDM_Green',  (0.028, 0.340, 0.125, 1.0), 0.84, 0.0, 'T_QF_EPDM_Detail_N.png', 'T_QF_EPDM_Detail_ORM.png'),
        ('MAT_Campus_Masonry',    (0.680, 0.620, 0.520, 1.0), 0.84, 0.0, 'T_QF_StoneMicro_N.png', 'T_QF_StoneMicro_ORM.png'),
        ('MAT_Campus_Timber',     (0.320, 0.145, 0.065, 1.0), 0.52, 0.0, None, None),
        ('MAT_Campus_Glass',      (0.160, 0.240, 0.290, 1.0), 0.08, 0.0, None, None),
        ('MAT_Campus_MetalPaint', (0.140, 0.180, 0.220, 1.0), 0.42, 0.15, None, None),
    ]
    for i, (mname, col_rgba, r, met, nf, of) in enumerate(specs):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(i * 1.4, 0.0, 0.0))
        obj = bpy.context.active_object
        obj.name = 'SM_Swatch_' + mname.replace('MAT_', '')
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)
        obj.data.materials.append(make_mat(mname, col_rgba, r, met, nf, of))

    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'CampusMaterials.blend'), compress=True)
    print('BLEND_LIB_SAVED', OUT / 'CampusMaterials.blend')


if __name__ == '__main__':
    build_turf_grass(1024)
    build_epdm_granules(1024)
    build_stone_micro(1024)
    build_blender_material_library()
