"""UE 5.9 Material & Vivid Daylight Lookdev Pass (fibres3 + EPDM granules + Grass Turf + Campus PBR).
- Imports 6 Blender-authored 1024x1024 seamless PBR maps into /Game/Qingfu/GlobalSurfaces/
- Upgrades Pitch_M_Default & QFS_Turf_* with dual-scale grass-blade normals, blade AO,
  grazing Fresnel grass velvet sheen, micro-roughness, and lush emerald mow-stripe pigments
- Upgrades M_QF_Horizontal & MI_QF_EPDM_{Red,Green} with dual-scale compacted EPDM rubber
  granule normals, pore AO, gritty rubber roughness [0.66..0.95], and vibrant track/court pigments
- Upgrades Masonry_M_Default, M_Default_SG, M_Default_VG, M_Tint_QFS_Curb_* with true triplanar
  stone/stucco micro-grain + micro-normal + roughness breakup + clamped energy-conserving albedo
- Tunes campus Glass, Roof, Wood, Painted Metal/Coating/Bin/Alloy/Iron, and Foliage translucency
- Upgrades CampusDesktop_Blender_PhysicalFinish lighting, SkyAtmosphere, SkyLight, and
  PostProcessVolume to match the bright, crisp, vivid sunlit feel of the Web edition.
"""
from pathlib import Path
import unreal as u, json, collections

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
folder = '/Game/Qingfu/GlobalSurfaces'
base = '/Game/Qingfu/PhysicalFinishV2'
world = '/Game/Qingfu/Maps/CampusDesktop_Blender_PhysicalFinish'
tex_src = root / 'Migration' / 'MaterialLookdev' / 'Textures'
TAG = 'fibres3_vivid'

A = u.EditorAssetLibrary
E = u.MaterialEditingLibrary
P = u.MaterialProperty
AT = u.AssetToolsHelpers.get_asset_tools()


def need(v, msg='UE material operation failed'):
    if not v:
        raise RuntimeError(msg)
    return v


def import_tex(name, is_normal):
    path = folder + '/' + name
    if A.does_asset_exist(path):
        A.delete_asset(path)
    t = u.AssetImportTask()
    t.filename = str(tex_src / (name + '.png'))
    t.destination_path = folder
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = False
    AT.import_asset_tasks([t])
    tex = need(u.load_asset(path), 'import ' + name)
    tex.set_editor_property('srgb', False)
    tex.set_editor_property('compression_settings',
                            u.TextureCompressionSettings.TC_NORMALMAP if is_normal else u.TextureCompressionSettings.TC_MASKS)
    if is_normal:
        tex.set_editor_property('flip_green_channel', False)
    need(A.save_loaded_asset(tex, False), 'save ' + name)
    return tex


def node(m, k, x, y, **kw):
    n = need(E.create_material_expression(m, getattr(u, 'MaterialExpression' + k), x, y), k)
    for name, v in kw.items():
        n.set_editor_property(name, v)
    return n


def link(a, p, b, q):
    need(E.connect_material_expressions(a, p, b, q), f'{type(a)}:{p}->{type(b)}:{q}')


def mask(m, src, r, g, b, x, y):
    cm = node(m, 'ComponentMask', x, y, r=r, g=g, b=b, a=False)
    link(src, '', cm, '')
    return cm


def world_xy_normal_to_tangent(m, norm_sample, strength, x, y):
    """Convert a world-XY tangent normal texture sample into mesh tangent-space normal."""
    xy = mask(m, norm_sample, True, True, False, x, y)
    sc = node(m, 'Multiply', x + 190, y, const_b=strength)
    link(xy, '', sc, 'A')
    zero = node(m, 'Constant', x + 190, y + 110, r=0.0)
    app = node(m, 'AppendVector', x + 380, y)
    link(sc, '', app, 'A'); link(zero, '', app, 'B')
    tr = node(m, 'Transform', x + 580, y,
              transform_source_type=u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
              transform_type=u.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    link(app, '', tr, '')
    up = node(m, 'Constant3Vector', x + 580, y + 130, constant=u.LinearColor(0, 0, 1, 0))
    add = node(m, 'Add', x + 790, y)
    link(tr, '', add, 'A'); link(up, '', add, 'B')
    nrm = node(m, 'Normalize', x + 970, y)
    link(add, '', nrm, '')
    return nrm


def distance_factor(m, wp, start_cm, range_cm, far_val, x, y):
    cam = node(m, 'CameraPositionWS', x, y)
    dist = node(m, 'Distance', x + 230, y)
    link(wp, '', dist, 'A'); link(cam, '', dist, 'B')
    sub = node(m, 'Subtract', x + 430, y, const_b=start_cm)
    link(dist, '', sub, 'A')
    div = node(m, 'Multiply', x + 620, y, const_b=1.0 / range_cm)
    link(sub, '', div, 'A')
    sat = node(m, 'Saturate', x + 810, y)
    link(div, '', sat, '')
    lerp = node(m, 'LinearInterpolate', x + 1010, y, const_a=1.0, const_b=far_val)
    link(sat, '', lerp, 'Alpha')
    return lerp


def triplanar_sample(m, wp, wx, wy, wz, tex, sampler_type, period, channel, y0):
    uv_xy = mask(m, wp, True, True, False, -2300, y0)
    uv_xz = mask(m, wp, True, False, True, -2300, y0 + 200)
    uv_yz = mask(m, wp, False, True, True, -2300, y0 + 400)
    out_nodes = []
    for uv_n, w_n, yy in [(uv_xy, wz, y0), (uv_xz, wy, y0 + 200), (uv_yz, wx, y0 + 400)]:
        sc = node(m, 'Multiply', -2080, yy, const_b=1.0 / period)
        link(uv_n, '', sc, 'A')
        sp = node(m, 'TextureSample', -1860, yy, texture=tex, sampler_type=sampler_type)
        link(sc, '', sp, 'UVs')
        mul = node(m, 'Multiply', -1560, yy)
        link(sp, channel, mul, 'A'); link(w_n, '', mul, 'B')
        out_nodes.append(mul)
    a1 = node(m, 'Add', -1340, y0 + 100); link(out_nodes[0], '', a1, 'A'); link(out_nodes[1], '', a1, 'B')
    a2 = node(m, 'Add', -1140, y0 + 210); link(a1, '', a2, 'A'); link(out_nodes[2], '', a2, 'B')
    return a2


# 1. Scan level targets first, then unload to Entry map to keep D3D12 fast & crash-free
loaded = u.EditorLoadingAndSavingUtils.load_map(world)
assert loaded
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()

plan = json.loads((root / 'Migration/world_finishes_plan.json').read_text(encoding='utf8'))['variants']
counts = collections.Counter()
targets = {}
for a in actors:
    for c in a.get_components_by_class(u.StaticMeshComponent):
        if not c.get_editor_property('static_mesh'):
            continue
        for m in c.get_materials():
            if not m:
                continue
            n = m.get_name()
            if n.startswith('QFS_Turf_'):
                kind = 'Pitch'
            elif n.startswith('MI_Mineral_'):
                v = plan[n.split('_')[-1]]
                if v['originalRough'] < 0.65 or v['originalMetal'] > 0.1 or v['baseTexture'] or not v['normal']:
                    continue
                kind = 'Masonry'
            else:
                continue
            targets[m.get_path_name()] = (m.get_path_name(), kind)
            counts[kind] += 1

assert u.EditorLoadingAndSavingUtils.load_map('/Engine/Maps/Entry')

# 2. Import Blender-authored 1024x1024 seamless textures
T_Turf_N = import_tex('T_QF_TurfGrass_N', True)
T_Turf_ORM = import_tex('T_QF_TurfGrass_ORM', False)
T_EPDM_N = import_tex('T_QF_EPDM_Detail_N', True)
T_EPDM_ORM = import_tex('T_QF_EPDM_Detail_ORM', False)
T_Stone_N = import_tex('T_QF_StoneMicro_N', True)
T_Stone_ORM = import_tex('T_QF_StoneMicro_ORM', False)
blend_norm_fn = need(u.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals'),
                     'BlendAngleCorrectedNormals')


# 3. Build Pitch (Soccer Grass Turf) master shader
def build_pitch_master(m):
    if str(A.get_metadata_tag(m, 'DetailPass')) == TAG:
        return
    old_bc = need(E.get_material_property_input_node(m, P.MP_BASE_COLOR), 'pitch base color')
    bc_pin = str(E.get_material_property_input_node_output_name(m, P.MP_BASE_COLOR))
    bc_pin = '' if bc_pin == 'None' else bc_pin

    wp = node(m, 'WorldPosition', -3100, -2500)
    uv_xy = mask(m, wp, True, True, False, -2860, -2500)

    # Distance fades: fine blades crisp near feet, medium tufts visible across full pitch
    near_fade = distance_factor(m, wp, 1200.0, 6500.0, 0.35, -3100, -3200)
    far_fade = distance_factor(m, wp, 5000.0, 22000.0, 0.30, -3100, -2950)

    # Layer 1: Fine individual grass blades (32 cm tile)
    sc_fine = node(m, 'Multiply', -2600, -2680, const_b=1.0 / 32.0); link(uv_xy, '', sc_fine, 'A')
    sp_fine_orm = node(m, 'TextureSample', -2360, -2680, texture=T_Turf_ORM, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    link(sc_fine, '', sp_fine_orm, 'UVs')
    sp_fine_n = node(m, 'TextureSample', -2360, -2200, texture=T_Turf_N, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    link(sc_fine, '', sp_fine_n, 'UVs')

    # Layer 2: Visible grass tufts & turf clumps (115 cm tile — clearly readable at 5..40 m)
    sc_med = node(m, 'Multiply', -2600, -2420, const_b=1.0 / 115.0); link(uv_xy, '', sc_med, 'A')
    sp_med_orm = node(m, 'TextureSample', -2360, -2420, texture=T_Turf_ORM, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    link(sc_med, '', sp_med_orm, 'UVs')
    sp_med_n = node(m, 'TextureSample', -2360, -1960, texture=T_Turf_N, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    link(sc_med, '', sp_med_n, 'UVs')

    # Layer 3: Mid-range organic grass grain & density variation (420 cm tile — reads across stadium)
    sc_broad = node(m, 'Multiply', -2600, -1700, const_b=1.0 / 420.0); link(uv_xy, '', sc_broad, 'A')
    sp_broad_orm = node(m, 'TextureSample', -2360, -1700, texture=T_Turf_ORM, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    link(sc_broad, '', sp_broad_orm, 'UVs')
    sp_broad_n = node(m, 'TextureSample', -2360, -1460, texture=T_Turf_N, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    link(sc_broad, '', sp_broad_n, 'UVs')

    # BaseColor: Strong multi-scale grass blade/tuft cavity AO + natural color breakup
    ao_fine = node(m, 'LinearInterpolate', -1900, -2760, const_a=0.46, const_b=1.18)
    link(sp_fine_orm, 'R', ao_fine, 'Alpha')
    ao_med = node(m, 'LinearInterpolate', -1900, -2560, const_a=0.68, const_b=1.16)
    link(sp_med_orm, 'R', ao_med, 'Alpha')
    ao_far = node(m, 'LinearInterpolate', -1900, -1560, const_a=0.84, const_b=1.12)
    link(sp_broad_orm, 'R', ao_far, 'Alpha')
    ao_12 = node(m, 'Multiply', -1640, -2680)
    link(ao_fine, '', ao_12, 'A'); link(ao_med, '', ao_12, 'B')
    ao_comb = node(m, 'Multiply', -1440, -2680)
    link(ao_12, '', ao_comb, 'A'); link(ao_far, '', ao_comb, 'B')

    # Blade/tuft color breakup centered on 0.5 (organic chlorophyll & dry tip variation)
    c_fine = node(m, 'Subtract', -1900, -2360, const_b=0.5); link(sp_fine_orm, 'B', c_fine, 'A')
    c_fine_g = node(m, 'Multiply', -1680, -2360, const_b=0.56); link(c_fine, '', c_fine_g, 'A')
    c_med = node(m, 'Subtract', -1900, -2200, const_b=0.5); link(sp_med_orm, 'B', c_med, 'A')
    c_med_g = node(m, 'Multiply', -1680, -2200, const_b=0.44); link(c_med, '', c_med_g, 'A')
    c_broad = node(m, 'Subtract', -1900, -1700, const_b=0.5); link(sp_broad_orm, 'B', c_broad, 'A')
    c_broad_g = node(m, 'Multiply', -1680, -1700, const_b=0.30); link(c_broad, '', c_broad_g, 'A')
    c_broad_f = node(m, 'Multiply', -1460, -1700); link(c_broad_g, '', c_broad_f, 'A'); link(far_fade, '', c_broad_f, 'B')
    c_fm = node(m, 'Add', -1460, -2300); link(c_fine_g, '', c_fm, 'A'); link(c_med_g, '', c_fm, 'B')
    c_sum = node(m, 'Add', -1260, -2360); link(c_fm, '', c_sum, 'A'); link(c_broad_f, '', c_sum, 'B')
    c_mul = node(m, 'Add', -1060, -2360, const_b=1.0); link(c_sum, '', c_mul, 'A')

    mod_total = node(m, 'Multiply', -860, -2520); link(ao_comb, '', mod_total, 'A'); link(c_mul, '', mod_total, 'B')
    lit_bc = node(m, 'Multiply', -640, -2520); link(old_bc, bc_pin, lit_bc, 'A'); link(mod_total, '', lit_bc, 'B')

    # Subtle natural grazing grass velvet tip highlight (not neon wash)
    fres = node(m, 'Fresnel', -1060, -2960, exponent=4.0, base_reflect_fraction=0.0)
    fres_col = node(m, 'Constant3Vector', -1060, -2810, constant=u.LinearColor(0.045, 0.095, 0.016, 1.0))
    fres_mul = node(m, 'Multiply', -840, -2880); link(fres, '', fres_mul, 'A'); link(fres_col, '', fres_mul, 'B')
    fres_sc = node(m, 'Multiply', -640, -2880, const_b=0.22); link(fres_mul, '', fres_sc, 'A')
    bc_with_sheen = node(m, 'Add', -420, -2640); link(lit_bc, '', bc_with_sheen, 'A'); link(fres_sc, '', bc_with_sheen, 'B')
    bc_clamp = node(m, 'Clamp', -200, -2640, min_default=0.01, max_default=0.88)
    link(bc_with_sheen, '', bc_clamp, '')
    need(E.connect_material_property(bc_clamp, '', P.MP_BASE_COLOR))

    # Roughness: velvety matte natural turf (0.86..0.98) + low grass specular (0.10) to prevent sun glare
    r_mix = node(m, 'LinearInterpolate', -1120, -2200, const_alpha=0.45)
    link(sp_fine_orm, 'G', r_mix, 'A'); link(sp_med_orm, 'G', r_mix, 'B')
    r_lift = node(m, 'Add', -800, -2200, const_b=0.22); link(r_mix, '', r_lift, 'A')
    r_clamp = node(m, 'Clamp', -420, -2200, min_default=0.86, max_default=0.98)
    link(r_lift, '', r_clamp, '')
    need(E.connect_material_property(r_clamp, '', P.MP_ROUGHNESS))
    spec_turf = node(m, 'Constant', -420, -2340, r=0.10)
    need(E.connect_material_property(spec_turf, '', P.MP_SPECULAR))

    # Ambient Occlusion from blade + tuft cavity
    ao_out = node(m, 'LinearInterpolate', -420, -2000, const_a=0.40, const_b=1.0)
    link(sp_fine_orm, 'R', ao_out, 'Alpha')
    need(E.connect_material_property(ao_out, '', P.MP_AMBIENT_OCCLUSION))

    # Triple-scale grass-blade/tuft normal transformed accurately to tangent space
    n_fine_ts = world_xy_normal_to_tangent(m, sp_fine_n, 2.50, -2040, -2140)
    n_med_ts = world_xy_normal_to_tangent(m, sp_med_n, 1.50, -2040, -1840)
    n_far_ts = world_xy_normal_to_tangent(m, sp_broad_n, 0.70, -2040, -1460)
    n_mf = node(m, 'MaterialFunctionCall', -960, -1960, material_function=blend_norm_fn)
    link(n_far_ts, '', n_mf, 'BaseNormal'); link(n_med_ts, '', n_mf, 'AdditionalNormal')
    n_comb = node(m, 'MaterialFunctionCall', -740, -1960, material_function=blend_norm_fn)
    link(n_mf, '', n_comb, 'BaseNormal'); link(n_fine_ts, '', n_comb, 'AdditionalNormal')
    flat_n = node(m, 'Constant3Vector', -740, -1740, constant=u.LinearColor(0, 0, 1, 0))
    n_faded = node(m, 'LinearInterpolate', -460, -1880)
    link(flat_n, '', n_faded, 'A'); link(n_comb, '', n_faded, 'B'); link(near_fade, '', n_faded, 'Alpha')
    n_final = node(m, 'Normalize', -220, -1880); link(n_faded, '', n_final, '')
    need(E.connect_material_property(n_final, '', P.MP_NORMAL))

    for usage in [u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, u.MaterialUsage.MATUSAGE_NANITE]:
        E.set_base_material_usage(m, usage, True)
    E.recompile_material(m)
    A.set_metadata_tag(m, 'DetailPass', TAG)
    need(A.save_loaded_asset(m, False), 'save pitch master')


# 4. Build Masonry / Stone / Plaster / Curb triplanar PBR master shader
def build_masonry_master(m):
    if str(A.get_metadata_tag(m, 'DetailPass')) == TAG:
        return
    old_bc = need(E.get_material_property_input_node(m, P.MP_BASE_COLOR), 'masonry base color')
    bc_pin = str(E.get_material_property_input_node_output_name(m, P.MP_BASE_COLOR))
    bc_pin = '' if bc_pin == 'None' else bc_pin

    wp = node(m, 'WorldPosition', -3100, -2500)
    dist_fade = distance_factor(m, wp, 3000.0, 15000.0, 0.35, -3100, -3150)

    # True 3-way triplanar weights abs(VertexNormalWS)^4
    vn = node(m, 'VertexNormalWS', -3100, -1900)
    an = node(m, 'Abs', -2880, -1900); link(vn, '', an, '')
    pw = node(m, 'Power', -2680, -1900, const_exponent=4.0); link(an, '', pw, 'Base')
    px = mask(m, pw, True, False, False, -2460, -2060)
    py = mask(m, pw, False, True, False, -2460, -1900)
    pz = mask(m, pw, False, False, True, -2460, -1740)
    s1 = node(m, 'Add', -2240, -1980); link(px, '', s1, 'A'); link(py, '', s1, 'B')
    s2 = node(m, 'Add', -2060, -1900); link(s1, '', s2, 'A'); link(pz, '', s2, 'B')
    s_safe = node(m, 'Add', -1880, -1900, const_b=0.0001); link(s2, '', s_safe, 'A')
    wx = node(m, 'Divide', -1680, -2060); link(px, '', wx, 'A'); link(s_safe, '', wx, 'B')
    wy = node(m, 'Divide', -1680, -1900); link(py, '', wy, 'A'); link(s_safe, '', wy, 'B')
    wz = node(m, 'Divide', -1680, -1740); link(pz, '', wz, 'A'); link(s_safe, '', wz, 'B')

    fine_tone = triplanar_sample(m, wp, wx, wy, wz, T_Stone_ORM, u.MaterialSamplerType.SAMPLERTYPE_MASKS, 64.0, 'B', -2820)
    broad_tone = triplanar_sample(m, wp, wx, wy, wz, T_Stone_ORM, u.MaterialSamplerType.SAMPLERTYPE_MASKS, 680.0, 'B', -1440)

    c_f = node(m, 'Subtract', -880, -2540, const_b=0.5); link(fine_tone, '', c_f, 'A')
    g_f = node(m, 'Multiply', -680, -2540, const_b=0.34); link(c_f, '', g_f, 'A')
    c_b = node(m, 'Subtract', -880, -2260, const_b=0.5); link(broad_tone, '', c_b, 'A')
    g_b = node(m, 'Multiply', -680, -2260, const_b=0.20); link(c_b, '', g_b, 'A')
    g_bf = node(m, 'Multiply', -480, -2260); link(g_b, '', g_bf, 'A'); link(dist_fade, '', g_bf, 'B')

    delta = node(m, 'Add', -280, -2420); link(g_f, '', delta, 'A'); link(g_bf, '', delta, 'B')
    # Slight clean daylight brightness lift (+4%) while strictly clamped <= 0.94
    white = node(m, 'Add', -80, -2420, const_b=1.04); link(delta, '', white, 'A')
    tint = node(m, 'Multiply', 120, -2420); link(old_bc, bc_pin, tint, 'A'); link(white, '', tint, 'B')
    bc_clamp = node(m, 'Clamp', 320, -2420, min_default=0.01, max_default=0.94)
    link(tint, '', bc_clamp, '')
    need(E.connect_material_property(bc_clamp, '', P.MP_BASE_COLOR))

    old_r = E.get_material_property_input_node(m, P.MP_ROUGHNESS)
    if old_r:
        r_pin = str(E.get_material_property_input_node_output_name(m, P.MP_ROUGHNESS))
        r_pin = '' if r_pin == 'None' else r_pin
        r_d = node(m, 'Multiply', -80, -2140, const_b=-0.22); link(delta, '', r_d, 'A')
        r_a = node(m, 'Add', 120, -2140); link(old_r, r_pin, r_a, 'A'); link(r_d, '', r_a, 'B')
        r_c = node(m, 'Clamp', 320, -2140, min_default=0.38, max_default=0.96)
        link(r_a, '', r_c, '')
        need(E.connect_material_property(r_c, '', P.MP_ROUGHNESS))

    for usage in [u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, u.MaterialUsage.MATUSAGE_NANITE]:
        E.set_base_material_usage(m, usage, True)
    E.recompile_material(m)
    A.set_metadata_tag(m, 'DetailPass', TAG)
    need(A.save_loaded_asset(m, False), 'save masonry master')


# 5. Rebuild M_QF_Horizontal for gritty dual-scale compacted EPDM rubber track & courts
def upgrade_epdm():
    m = need(u.load_asset('/Game/QF_Lookdev121_v1/Master/M_QF_Horizontal'), 'M_QF_Horizontal')
    E.delete_all_material_expressions(m)

    wp = node(m, 'WorldPosition', -2500, -100)
    uv_xy = mask(m, wp, True, True, False, -2260, -100)

    pigment = node(m, 'VectorParameter', -900, 420, parameter_name='PigmentLinear',
                   default_value=u.LinearColor(0.45, 0.088, 0.062, 1.0))
    # Keep CoordinateScale parameter for MI compatibility; default fine EPDM period = 26 cm
    coord_scale = node(m, 'VectorParameter', -2260, 140, parameter_name='CoordinateScale',
                       default_value=u.LinearColor(1.0 / 26.0, 1.0 / 26.0, 0.0, 0.0))
    sc_rg = mask(coord_scale, True, True, False, -2040, 140) if False else mask(m, coord_scale, True, True, False, -2040, 140)
    uv_fine = node(m, 'Multiply', -1820, -60); link(uv_xy, '', uv_fine, 'A'); link(sc_rg, '', uv_fine, 'B')
    uv_med = node(m, 'Multiply', -1820, 220, const_b=1.0 / 95.0); link(uv_xy, '', uv_med, 'A')

    near_fade = distance_factor(m, wp, 1400.0, 6800.0, 0.35, -2500, -560)

    n_fine = node(m, 'TextureSampleParameter2D', -1540, -340, parameter_name='NormalTile', texture=T_EPDM_N,
                  sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    link(uv_fine, '', n_fine, 'UVs')
    orm_fine = node(m, 'TextureSampleParameter2D', -1540, 40, parameter_name='SurfaceData', texture=T_EPDM_ORM,
                    sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    link(uv_fine, '', orm_fine, 'UVs')

    n_med = node(m, 'TextureSample', -1540, -620, texture=T_EPDM_N,
                 sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    link(uv_med, '', n_med, 'UVs')
    orm_med = node(m, 'TextureSample', -1540, 360, texture=T_EPDM_ORM,
                   sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    link(uv_med, '', orm_med, 'UVs')

    # Albedo = PigmentLinear * PoreAO(0.62..1.12) * CrumbFleck(0.82..1.18) * MedDrift(0.92..1.08)
    pore_ao = node(m, 'LinearInterpolate', -1140, 40, const_a=0.62, const_b=1.12)
    link(orm_fine, 'R', pore_ao, 'Alpha')
    fleck_c = node(m, 'Subtract', -1140, 220, const_b=0.5); link(orm_fine, 'B', fleck_c, 'A')
    fleck_g = node(m, 'Multiply', -940, 220, const_b=0.78); link(fleck_c, '', fleck_g, 'A')
    fleck_m = node(m, 'Add', -740, 220, const_b=1.0); link(fleck_g, '', fleck_m, 'A')

    med_c = node(m, 'Subtract', -1140, 380, const_b=0.5); link(orm_med, 'B', med_c, 'A')
    med_g = node(m, 'Multiply', -940, 380, const_b=0.34); link(med_c, '', med_g, 'A')
    med_m = node(m, 'Add', -740, 380, const_b=1.0); link(med_g, '', med_m, 'A')

    t1 = node(m, 'Multiply', -540, 160); link(pore_ao, '', t1, 'A'); link(fleck_m, '', t1, 'B')
    t2 = node(m, 'Multiply', -360, 220); link(t1, '', t2, 'A'); link(med_m, '', t2, 'B')
    bc = node(m, 'Multiply', -180, 320); link(pigment, '', bc, 'A'); link(t2, '', bc, 'B')
    bc_c = node(m, 'Clamp', 20, 320, min_default=0.01, max_default=0.92); link(bc, '', bc_c, '')
    need(E.connect_material_property(bc_c, '', P.MP_BASE_COLOR))

    # Dead-matte porous EPDM rubber roughness [0.93..0.99] + very low micro-cavity specular [0.04..0.07]
    # Eliminates glossy white sun glare while preserving tactile granule bump relief via Normal + Pore AO
    r_mix = node(m, 'LinearInterpolate', -540, 40, const_alpha=0.28)
    link(orm_fine, 'G', r_mix, 'A'); link(orm_med, 'G', r_mix, 'B')
    r_remap = node(m, 'LinearInterpolate', -340, 40, const_a=0.93, const_b=0.99)
    link(r_mix, '', r_remap, 'Alpha')
    need(E.connect_material_property(r_remap, '', P.MP_ROUGHNESS))

    spec_epdm = node(m, 'LinearInterpolate', -180, 140, const_a=0.03, const_b=0.07)
    link(orm_fine, 'R', spec_epdm, 'Alpha')
    need(E.connect_material_property(spec_epdm, '', P.MP_SPECULAR))

    # Inter-crumb AO
    ao_c = node(m, 'LinearInterpolate', -180, -100, const_a=0.52, const_b=1.0)
    link(orm_fine, 'R', ao_c, 'Alpha')
    need(E.connect_material_property(ao_c, '', P.MP_AMBIENT_OCCLUSION))

    # Dual-scale crisp rubber granule normal transformed to tangent space + distance-faded
    nt_fine = world_xy_normal_to_tangent(m, n_fine, 2.20, -1220, -340)
    nt_med = world_xy_normal_to_tangent(m, n_med, 0.95, -1220, -640)
    n_blend = node(m, 'MaterialFunctionCall', -140, -440, material_function=blend_norm_fn)
    link(nt_med, '', n_blend, 'BaseNormal'); link(nt_fine, '', n_blend, 'AdditionalNormal')
    flat_n = node(m, 'Constant3Vector', -140, -260, constant=u.LinearColor(0, 0, 1, 0))
    n_faded = node(m, 'LinearInterpolate', 160, -360)
    link(flat_n, '', n_faded, 'A'); link(n_blend, '', n_faded, 'B'); link(near_fade, '', n_faded, 'Alpha')
    n_out = node(m, 'Normalize', 380, -360); link(n_faded, '', n_out, '')
    need(E.connect_material_property(n_out, '', P.MP_NORMAL))

    for usage in [u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, u.MaterialUsage.MATUSAGE_NANITE]:
        E.set_base_material_usage(m, usage, True)
    E.recompile_material(m)
    A.set_metadata_tag(m, 'DetailPass', TAG)
    need(A.save_loaded_asset(m, False), 'save M_QF_Horizontal')

    # Update Red Track & Green Court MIs with rich deep athletic terracotta red & crisp court emerald
    for mi_name, rgb in [
        ('MI_QF_EPDM_Red',   (0.320, 0.042, 0.028, 1.0)),  # Rich athletic terracotta track red
        ('MI_QF_EPDM_Green', (0.018, 0.240, 0.088, 1.0)),  # Rich athletic EPDM court emerald
    ]:
        mi = need(u.load_asset('/Game/QF_Lookdev121_v1/Materials/' + mi_name), mi_name)
        E.set_material_instance_texture_parameter_value(mi, 'NormalTile', T_EPDM_N)
        E.set_material_instance_texture_parameter_value(mi, 'SurfaceData', T_EPDM_ORM)
        E.set_material_instance_vector_parameter_value(mi, 'PigmentLinear', u.LinearColor(*rgb))
        E.set_material_instance_vector_parameter_value(mi, 'CoordinateScale', u.LinearColor(1.0 / 24.0, 1.0 / 24.0, 0.0, 0.0))
        E.update_material_instance(mi)
        need(A.save_loaded_asset(mi, False), 'save ' + mi_name)


# 6. Apply Pitch & Masonry masters and reparent all 765 MIs + vibrant Turf pigments
parents = {}
def parent(src, kind):
    if src.get_path_name().startswith(folder + '/'):
        return src
    key = (src.get_path_name(), kind)
    if key in parents:
        return parents[key]
    path = folder + '/' + kind + '_' + src.get_name()
    m = u.load_asset(path) if A.does_asset_exist(path) else need(A.duplicate_asset(src.get_path_name(), path))
    if isinstance(m, u.MaterialInstanceConstant):
        E.set_material_instance_parent(m, parent(src.get_editor_property('parent'), kind))
        E.update_material_instance(m)
        need(A.save_loaded_asset(m, False))
    else:
        if kind == 'Pitch':
            build_pitch_master(m)
        else:
            build_masonry_master(m)
    parents[key] = m
    return m


for name in ['M_Default_SG', 'M_Default_VG']:
    build_masonry_master(need(u.load_asset(base + '/Masters/' + name)))
for part in ['Bed', 'Face', 'Cap']:
    build_masonry_master(need(u.load_asset('/Game/Qingfu/Blender/Siteworks/Shared/M_Tint_QFS_Curb_' + part)))

upgrade_epdm()

TURF_COLORS = {
    'QFS_Turf_A':      (0.036, 0.235, 0.028, 1.0),  # Rich natural sunlit soccer grass stripe A
    'QFS_Turf_B':      (0.021, 0.155, 0.020, 1.0),  # Deep cross-mow grass stripe B
    'QFS_Turf_Border': (0.028, 0.195, 0.024, 1.0),  # Crisp field border turf
}
for m_path, kind in targets.values():
    m = need(u.load_asset(m_path))
    new = parent(m.get_editor_property('parent'), kind)
    E.set_material_instance_parent(m, new)
    if kind == 'Pitch' and m.get_name() in TURF_COLORS:
        E.set_material_instance_vector_parameter_value(m, 'BaseColorFactor', u.LinearColor(*TURF_COLORS[m.get_name()]))
    E.update_material_instance(m)
    need(A.save_loaded_asset(m, False))


# 7. Tune ALL other campus material families (Glass, Roof, Wood, Coating, Bin, Alloy, Iron, Foliage)
tuned_counts = collections.Counter()
mi_dir = base + '/MI'
for asset_path in A.list_assets(mi_dir, recursive=False, include_folder=False):
    name = asset_path.split('/')[-1].split('.')[0]
    fam = name.split('_')[1] if name.startswith('MI_') and len(name.split('_')) >= 3 else ''
    if fam not in ('Glass', 'Roof', 'Wood', 'Coating', 'Bin', 'Alloy', 'Iron', 'Rubber'):
        continue
    mi = u.load_asset(asset_path)
    if not isinstance(mi, u.MaterialInstanceConstant):
        continue
    if fam == 'Glass':
        E.set_material_instance_scalar_parameter_value(mi, 'RoughnessFactor', 0.09)
    elif fam == 'Rubber':
        E.set_material_instance_scalar_parameter_value(mi, 'RoughnessFactor', 0.96)
        E.set_material_instance_scalar_parameter_value(mi, 'SpecularFactor', 0.05)
    elif fam == 'Roof':
        E.set_material_instance_scalar_parameter_value(mi, 'RoughnessFactor', 0.38)
    elif fam == 'Wood':
        E.set_material_instance_scalar_parameter_value(mi, 'RoughnessFactor', 0.50)
        E.set_material_instance_scalar_parameter_value(mi, 'QF_Response', 0.95)
    elif fam == 'Coating':
        # Keep painted metal crisp & distinct from matte plaster/stone
        cur_r = E.get_material_instance_scalar_parameter_value(mi, 'RoughnessFactor')
        E.set_material_instance_scalar_parameter_value(mi, 'RoughnessFactor', min(max(cur_r * 0.86, 0.36), 0.54))
    elif fam == 'Bin':
        E.set_material_instance_scalar_parameter_value(mi, 'RoughnessFactor', 0.46)
    elif fam == 'Alloy':
        cur_r = E.get_material_instance_scalar_parameter_value(mi, 'RoughnessFactor')
        E.set_material_instance_scalar_parameter_value(mi, 'RoughnessFactor', min(max(cur_r * 0.88, 0.32), 0.48))
    elif fam == 'Iron':
        E.set_material_instance_scalar_parameter_value(mi, 'RoughnessFactor', 0.40)
    E.update_material_instance(mi)
    need(A.save_loaded_asset(mi, False), 'save ' + name)
    tuned_counts[fam] += 1

# Lift foliage sunlight transmission & lush vibrancy (without touching WPO / VSM perf)
for plant_mat in [
    base + '/Plants/M_LeafSolid_InstanceRGB_Foliage',
    base + '/Plants/M_LeafMasked0_InstanceRGB_Foliage',
    base + '/Plants/M_LeafMasked1_InstanceRGB_Foliage',
    base + '/Plants/M_PlantVertexAlbedo_Foliage',
]:
    if not A.does_asset_exist(plant_mat):
        continue
    pm = u.load_asset(plant_mat)
    if str(A.get_metadata_tag(pm, 'VividFoliage')) == TAG:
        continue
    old_bc = E.get_material_property_input_node(pm, P.MP_BASE_COLOR)
    if old_bc:
        pin = str(E.get_material_property_input_node_output_name(pm, P.MP_BASE_COLOR))
        pin = '' if pin == 'None' else pin
        lift = node(pm, 'Multiply', -180, 480, const_b=1.14)
        link(old_bc, pin, lift, 'A')
        cl = node(pm, 'Clamp', 20, 480, min_default=0.01, max_default=0.92)
        link(lift, '', cl, '')
        need(E.connect_material_property(cl, '', P.MP_BASE_COLOR))
        # Stronger sunlit leaf subsurface glow (0.24)
        sss = node(pm, 'Multiply', -120, 1220, const_b=0.24)
        link(cl, '', sss, 'A')
        need(E.connect_material_property(sss, '', P.MP_SUBSURFACE_COLOR))
        E.recompile_material(pm)
        A.set_metadata_tag(pm, 'VividFoliage', TAG)
        need(A.save_loaded_asset(pm, False), 'save ' + plant_mat)
        tuned_counts['FoliageMaster'] += 1


# 8. Reload campus map & apply Vivid Web-Matched Daylight Sky, SkyLight, Sun & PostProcess
loaded = u.EditorLoadingAndSavingUtils.load_map(world)
assert loaded
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()

sun, = [a for a in actors if isinstance(a, u.DirectionalLight)]
sc = sun.get_component_by_class(u.DirectionalLightComponent)
sun.modify(); sc.modify()
sc.set_intensity(85000.0)
sc.set_editor_property('use_temperature', True)
sc.set_editor_property('temperature', 5850.0)
sc.set_editor_property('indirect_lighting_intensity', 1.35)
sc.set_editor_property('contact_shadow_length_in_ws', True)
sc.set_editor_property('contact_shadow_length', 4.5)

sky, = [a for a in actors if isinstance(a, u.SkyLight)]
slc = sky.get_component_by_class(u.SkyLightComponent)
sky.modify(); slc.modify()
slc.set_intensity(1.45)
slc.set_light_color(u.LinearColor(0.92, 0.97, 1.0, 1.0))
slc.set_editor_property('lower_hemisphere_is_black', False)
slc.set_editor_property('lower_hemisphere_color', u.LinearColor(0.28, 0.30, 0.28, 1.0))
slc.set_editor_property('indirect_lighting_intensity', 1.30)
slc.set_editor_property('real_time_capture', True)
slc.recapture_sky()

atm, = [a for a in actors if isinstance(a, u.SkyAtmosphere)]
ac = atm.get_component_by_class(u.SkyAtmosphereComponent)
atm.modify(); ac.modify()
ac.set_editor_property('multi_scattering_factor', 1.35)
ac.set_editor_property('mie_scattering_scale', 0.0045)
ac.set_editor_property('rayleigh_scattering_scale', 0.036)

fogs = [a for a in actors if isinstance(a, u.ExponentialHeightFog)]
if fogs:
    fc = fogs[0].get_component_by_class(u.ExponentialHeightFogComponent)
    fogs[0].modify(); fc.modify()
    fc.set_editor_property('fog_density', 0.004)
    fc.set_editor_property('start_distance', 16000.0)

ppv, = [a for a in actors if isinstance(a, u.PostProcessVolume) and a.get_actor_label() == 'QF_DaylightExposure121']
ppv.modify()
s = ppv.get_editor_property('settings')
for k, v in [
    ('auto_exposure_bias', 0.26),
    ('auto_exposure_min_brightness', 5.0),
    ('auto_exposure_max_brightness', 16.5),
    ('color_saturation', u.Vector4(1.22, 1.22, 1.22, 1.0)),
    ('color_contrast', u.Vector4(1.06, 1.06, 1.06, 1.0)),
    ('color_gamma', u.Vector4(1.02, 1.02, 1.02, 1.0)),
    ('film_toe', 0.42),
    ('film_slope', 0.88),
    ('vignette_intensity', 0.08),
    ('bloom_intensity', 0.14),
    ('ambient_occlusion_intensity', 0.38),
]:
    s.set_editor_property('override_' + k, True)
    s.set_editor_property(k, v)
ppv.set_editor_property('settings', s)

need(u.EditorLoadingAndSavingUtils.save_map(loaded, world), 'save map')

summary = dict(
    tag=TAG,
    surface_slots=dict(counts),
    reparented_instances=len(targets),
    tuned_families=dict(tuned_counts),
    parent_paths=[x.get_path_name() for x in parents.values()],
    lighting=dict(sun_lux=85000.0, sun_temp_k=5850.0, sky_intensity=1.45,
                  lower_hemisphere_black=False, real_time_sky_capture=True,
                  exposure_bias=0.26, saturation=1.22, contrast=1.06, film_toe=0.42, vignette=0.08)
)
(root / 'Saved/vivid-materials-result.json').write_text(json.dumps(summary, indent=2), encoding='utf8')
print('VIVID_MATERIALS_OK', json.dumps(summary))
